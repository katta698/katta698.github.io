#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Classify unique re:Invent sessions into domains and score relevance.

    python scripts/reinvent_classify.py
    python scripts/reinvent_classify.py --audit     # report, write nothing
    python scripts/reinvent_classify.py --top 40    # show the top matches

Reads data/reinvent/unique-sessions.json, writes data/reinvent/classified.json.

TWO KINDS OF SIGNAL, KEPT APART
-------------------------------
AWS labels its own catalog: Topic, Area of Interest and Services are the
conference's taxonomy, not anybody's reading of it. Those are facts about the
session. A keyword found in the abstract is an inference -- useful, weaker,
and it must not be presented as the same thing.

So every domain assignment carries the signal that produced it:

    facet    AWS's own label said so
    keyword  the title or abstract said so, and nothing else did

A session whose only evidence is `keyword` is marked inferred, and the portal
has to show that differently from a facet match. This is the distinction the
whole research brief rests on, so it lives in the data rather than in prose
next to it.

RELEVANCE IS A PUBLISHED RUBRIC, NOT A FEELING
----------------------------------------------
Each session's score is the sum of named components (see WEIGHTS) and the
components are written into the output per session. A single opaque number
nobody can take apart is indistinguishable from one that was guessed -- so
`score_parts` is emitted alongside `score`, and the two are asserted to
agree.

No deployment detail belongs in this file. The rubric names AWS services and
public engineering concerns only.
"""
import argparse
import collections
import datetime
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "reinvent", "unique-sessions.json")
OUT = os.path.join(ROOT, "data", "reinvent", "classified.json")

# domain -> (topics, areas of interest, service substrings, keyword regexes)
# Facet names must match the catalog's own strings exactly; a name that can
# never match is a dead rule and the audit fails on it.
DOMAINS = [
    ("ec2-compute", "EC2 and compute",
     ["Compute"], ["Edge Computing"],
     ["Elastic Compute Cloud", "EC2 - Graviton", "EC2 Image Builder",
      "Compute Optimizer", "Parallel Computing", "Auto Scaling",
      "Elastic Fabric Adapter", "Outposts", "Local Zones", "Batch"],
     [r"\bgraviton\b", r"\barm64\b", r"\bright[- ]siz", r"\binstance type",
      r"\bspot instance", r"\bnitro\b", r"\bprocessor\b"]),

    ("ebs-storage", "EBS and storage",
     ["Storage"], ["Data Protection"],
     ["Elastic Block Store", "Simple Storage Service", "FSx", "EFS",
      "Elastic File System", "DataSync", "Storage Gateway", "S3 Tables",
      "File Cache", "Snowball"],
     [r"\bebs\b", r"\bgp3a?\b", r"\bio[12]\b", r"\bsnapshot", r"\bvolume",
      r"\bblock storage", r"\brecycle bin\b", r"\bdata lifecycle",
      r"\bunattached\b"]),

    ("finops-cost", "FinOps and cost optimization",
     [], ["Cost Optimization"],
     ["Billing and Cost Management", "Savings Plans", "Cost Explorer",
      "Compute Optimizer", "Budgets", "Marketplace"],
     [r"\bfinops\b", r"\bcost optimi", r"\bcost allocation", r"\bchargeback",
      r"\bshowback\b", r"\breserved instance", r"\bsavings plan",
      r"\bunit econom", r"\bcur\b", r"\bcost and usage report"]),

    ("observability", "Observability and monitoring",
     [], ["Monitoring & Observability"],
     ["CloudWatch", "Managed Service for Prometheus", "Managed Grafana",
      "X-Ray", "OpenSearch"],
     [r"\bobservab", r"\btelemetry\b", r"\bopentelemetry\b", r"\botel\b",
      r"\bmetrics?\b", r"\btracing\b", r"\bdashboards?\b", r"\bslo\b",
      r"\bcloudwatch omni\b"]),

    ("aiops-incident", "AIOps and incident management",
     [], ["Threat Detection & Incident Response"],
     ["DevOps Guru", "DevOps Agent", "Systems Manager Incident Manager",
      "Ops Agent"],
     [r"\broot cause", r"\brca\b", r"\bincident (response|management)\b",
      r"\baiops\b", r"\bon[- ]call\b", r"\bmean time to", r"\bmttr\b",
      r"\bremediat", r"\bself[- ]healing\b"]),

    ("multi-account-governance", "Multi-account governance",
     [], ["Management & Governance", "Governance, Risk & Compliance"],
     ["Organizations", "Control Tower", "AWS Config", "Service Catalog",
      "Resource Access Manager", "Account Management", "Audit Manager",
      "License Manager", "Resource Explorer"],
     [r"\bmulti[- ]account", r"\blanding zone\b", r"\bguardrail",
      r"\bscp\b", r"\bservice control polic", r"\borganization[- ]wide\b",
      r"\btagging (polic|strateg|complian)", r"\baggregator\b"]),

    ("security-compliance", "Security and compliance",
     ["Security & Identity"],
     ["Application Security", "Identity & Access Management", "DevSecOps",
      "Network & Infrastructure Security", "Zero Trust", "Culture of Security",
      "Cryptography and Post-Quantum", "Threat Intelligence", "Privacy",
      "Responsible AI", "Digital Sovereignty"],
     ["Identity and Access Management", "Security Hub", "GuardDuty",
      "Inspector", "Macie", "Secrets Manager", "Key Management",
      "Certificate Manager", "Shield", "WAF", "CloudTrail", "Verified",
      "Security Agent", "Security Token Service", "Detective",
      "Firewall Manager", "Network Firewall", "Payment Cryptography",
      "Directory Service", "Cognito", "Artifact", "Private Certificate"],
     [r"\bleast privilege\b", r"\bcompliance\b", r"\bencrypt",
      r"\bpost[- ]quantum\b", r"\bthreat model"]),

    ("infra-automation", "Infrastructure automation",
     [], ["Automation", "DevOps"],
     ["CloudFormation", "Cloud Development Kit", "Systems Manager",
      "Proton", "CodeBuild", "CodePipeline", "CodeDeploy", "CodeCommit",
      "Launch Wizard", "Resilience Hub", "Transform"],
     [r"\bterraform\b", r"\binfrastructure as code\b", r"\biac\b",
      r"\bgitops\b", r"\bci/?cd\b", r"\bpipelines?\b", r"\bdrift\b"]),

    ("networking", "Networking",
     ["Networking & Content Delivery"], [],
     ["Virtual Private Cloud", "Direct Connect", "Transit Gateway",
      "Route 53", "CloudFront", "Global Accelerator", "App Mesh",
      "Elastic Load Balancing", "PrivateLink", "Cloud WAN",
      "VPC Lattice", "Site-to-Site VPN"],
     [r"\bsubnet", r"\bbgp\b", r"\bdns\b", r"\bipv6\b", r"\bpeering\b",
      r"\begress\b", r"\blatency\b"]),

    ("analytics-reporting", "Analytics and reporting",
     ["Analytics"], ["Business Intelligence", "Open Data"],
     ["Athena", "Glue", "QuickSight", "Redshift", "EMR", "Kinesis",
      "Data Firehose", "Lake Formation", "DataZone", "MSK",
      "Managed Streaming", "OpenSearch", "SageMaker Unified Studio",
      "Clean Rooms", "Quick Suite", "Data Exchange", "Entity Resolution"],
     [r"\bduckdb\b", r"\biceberg\b", r"\bparquet\b", r"\bdata lake\b",
      r"\blakehouse\b", r"\bquery engine\b", r"\bsql\b"]),

    ("serverless", "Serverless",
     ["Serverless", "Application Integration"],
     ["Lambda-Based Applications", "Event-Driven Architecture"],
     ["Lambda", "EventBridge", "Step Functions", "Simple Queue Service",
      "Simple Notification Service", "API Gateway", "AppSync", "Fargate",
      "Simple Workflow", "Managed Workflows", "App Runner"],
     [r"\bevent[- ]driven\b", r"\bcold start", r"\bfan[- ]out\b",
      r"\bidempoten"]),

    ("backup-dr", "Backup and disaster recovery",
     [], ["Resilience", "Disaster Response & Recovery"],
     ["Backup", "Elastic Disaster Recovery", "Resilience Hub",
      "Application Recovery Controller"],
     [r"\bdisaster recover", r"\brpo\b", r"\brto\b", r"\bfailover\b",
      r"\bbackup polic", r"\bsnapshot lock\b", r"\bimmutab",
      r"\bair[- ]gap"]),

    ("containers-k8s", "Containers and Kubernetes",
     ["Containers"], ["Kubernetes"],
     ["Elastic Kubernetes Service", "Elastic Container Service",
      "Elastic Container Registry", "OpenShift", "App2Container",
      "Fargate", "Karpenter"],
     [r"\bkubernetes\b", r"\bk8s\b", r"\bcontainers?\b", r"\bhelm\b",
      r"\bservice mesh\b", r"\bsidecar\b"]),

    ("databases", "Databases",
     ["Databases"], ["Oracle", "SAP"],
     ["DynamoDB", "Aurora", "Relational Database Service", "ElastiCache",
      "DocumentDB", "Neptune", "Timestream", "Keyspaces", "MemoryDB",
      "Database Migration Service", "RDS", "Redshift", "Oracle", "SAP"],
     [r"\bpostgres", r"\bmysql\b", r"\bvector (database|index|search)\b",
      r"\bsharding\b", r"\breplica"]),

    # Deliberately narrow. Taking the whole "Business Agents" topic and the
    # "Agentic AI" area put 1,184 of 2,027 sessions here -- that is not a
    # filter, it is the catalog again, and it buried the handful of sessions
    # that are actually about agents operating infrastructure. General
    # agentic sessions belong to ai-ml; this domain is agents applied to ops.
    ("ai-infra-engineering", "AI-assisted infrastructure engineering",
     [], [],
     ["DevOps Agent", "Security Agent", "Ops Agent"],
     [r"\bagentic (ops|operations|sre|incident|remediat|infrastructure)",
      r"\bai[- ]?(assisted|driven|powered) (ops|operations|remediat|incident"
      r"|infrastructure|troubleshoot|root[- ]cause)",
      r"\bautonomous (remediat|operations|incident)",
      r"\bagents? (that |to )?(remediat|diagnos|triage|operate)",
      r"\bops agent\b", r"\bdevops agent\b"]),

    ("developer-productivity", "Developer productivity",
     ["Developer Tools"], ["Front-End Web & Mobile", "Workforce Development"],
     ["Kiro", "Q Developer", "Cloud9", "CodeCatalyst", "Amplify",
      "CodeArtifact", "Application Composer", "Quick Developer"],
     [r"\bdeveloper (experience|productivity|velocity)\b",
      r"\binner source\b", r"\bplatform team\b", r"\bgolden path\b"]),

    ("ai-ml", "AI and machine learning",
     ["Artificial Intelligence", "Business Agents"],
     ["Generative AI", "Machine Learning", "Responsible AI", "Agentic AI"],
     ["Bedrock", "SageMaker", "Comprehend", "Textract", "Rekognition",
      "Polly", "Transcribe", "Translate", "Lex", "Personalize",
      "Forecast", "Kendra", "Nova", "Trainium", "Inferentia"],
     [r"\bfoundation model", r"\bllm\b", r"\bfine[- ]tun", r"\brag\b",
      r"\bembedding", r"\bprompt engineering\b", r"\binference\b"]),

    ("migration-modernization", "Migration and modernization",
     ["Migration & Modernization", "Hybrid Cloud & Multicloud"],
     ["VMware", "Microsoft & .NET", "SaaS"],
     ["Application Migration Service", "Database Migration Service",
      "Transform", "Migration Hub", "App2Container", "Mainframe"],
     [r"\bmigrat", r"\bmoderniz", r"\blift and shift\b", r"\breplatform",
      r"\bhybrid cloud\b"]),

    ("well-architected", "Architecture and Well-Architected",
     ["Architecture"], ["Well-Architected Framework"],
     ["Well-Architected", "Resilience Hub"],
     [r"\bwell[- ]architected\b", r"\breference architecture\b",
      r"\btrade[- ]?offs?\b"]),

    ("emerging-tech", "Emerging technology",
     ["Open Source"],
     ["Sustainability", "Quantum Technologies", "Blockchain",
      "Internet of Things", "Robotics", "Edge Computing"],
     ["Braket", "IoT", "RoboMaker", "Ground Station"],
     [r"\bsustainab", r"\bcarbon\b", r"\bquantum\b", r"\bblockchain\b"]),
]

# The scoring rubric. Every component is named and its contribution is
# emitted per session, so a score can be taken apart.
WEIGHTS = {
    "priority_service": 8,    # a service this platform actually runs
    "priority_concern": 10,   # a named engineering concern, from the brief
    "domain_core": 6,         # lands in a domain central to platform work
    "level_advanced": 4,      # 300/400/500 -- depth over introduction
    "format_technical": 3,    # chalk talk, code talk, builders', workshop
    "format_shallow": -4,     # expo, meetup, event service, exam prep
}

# Services this platform operates. Public service names only.
PRIORITY_SERVICES = [
    "Elastic Block Store", "Elastic Compute Cloud", "EC2 - Graviton",
    "Compute Optimizer", "CloudWatch", "AWS Config", "Organizations",
    "CloudTrail", "Athena", "Glue", "QuickSight", "Lambda", "EventBridge",
    "DevOps Agent", "Systems Manager", "Backup", "Simple Storage Service",
    "Billing and Cost Management", "Savings Plans", "Control Tower",
    "Cloud Development Kit", "CloudFormation", "Resource Explorer",
    "Image Builder", "Auto Scaling", "Identity and Access Management",
]

# Engineering concerns named in the research brief. These are the questions
# the portal exists to answer, so a session touching one outranks a session
# that merely mentions a service in passing.
PRIORITY_CONCERNS = [
    (r"\bgp3a?\b|\bvolume type\b", "EBS volume type and gp3"),
    (r"\bunattached\b|\bidle (volume|resource)|\borphan", "unattached capacity"),
    (r"\bsnapshot (lock|governance|polic)|\brecycle bin\b|\bdata lifecycle manager\b|\bdlm\b",
     "snapshot governance"),
    (r"\bright[- ]siz|\bover[- ]provision|\bunderutili", "right-sizing"),
    (r"\bgraviton\b|\barm64\b|\bprocessor migration\b", "Graviton and ARM64"),
    (r"\bduckdb\b", "DuckDB query engine"),
    (r"\bcloudwatch omni\b|\bunified observability\b", "CloudWatch Omni"),
    (r"\bops agent\b|\bdeployment risk\b|\bchange risk\b", "Ops Agent and change risk"),
    (r"\broot cause|\brca\b|\bmttr\b", "root-cause analysis"),
    (r"\bmulti[- ]account|\borganization[- ]wide\b", "multi-account scale"),
    (r"\btagging (polic|strateg|complian)|\bapplication id\b", "tag compliance"),
    (r"\bcost and usage report\b|\bcur\b|\bchargeback|\bshowback", "CUR reporting"),
    (r"\bcompute optimizer\b", "Compute Optimizer"),
    (r"\bremediat", "automated remediation"),
]

# The most the rubric can award. Without this the scale offered an "80+"
# band it could never fill: the weights cap out at 79, so "no session scores
# above 80" read as "nothing here is highly relevant" when it actually meant
# the scale does not reach that far. Scores are normalised against this.
MAX_RAW = (WEIGHTS["priority_service"] * 3 + WEIGHTS["priority_concern"] * 3
           + WEIGHTS["domain_core"] * 3 + WEIGHTS["level_advanced"]
           + WEIGHTS["format_technical"])

CORE_DOMAINS = {
    "ec2-compute", "ebs-storage", "finops-cost", "observability",
    "aiops-incident", "multi-account-governance", "infra-automation",
    "backup-dr", "ai-infra-engineering",
}

TECHNICAL_FORMATS = {"Chalk talk", "Code talk", "Builders' session",
                     "Workshop", "Breakout session", "Lab"}
SHALLOW_FORMATS = {"Expo", "Meetup", "Event service", "Exam prep",
                   "Featured experience", "Gamified learning"}


def compiled():
    out = []
    for key, title, topics, areas, svcs, kws in DOMAINS:
        out.append((key, title, set(topics), set(areas),
                    [s.lower() for s in svcs],
                    [re.compile(k, re.I) for k in kws]))
    return out


def classify(s, facets, dom):
    """-> {domain_key: [signals]} for one session."""
    topics = {facets["Topic"][i] for i in s.get("tp") or []
              if i < len(facets["Topic"])}
    areas = {facets["Area of Interest"][i] for i in s.get("ai") or []
             if i < len(facets["Area of Interest"])}
    svcs = [facets["Services"][i] for i in s.get("sv") or []
            if i < len(facets["Services"])]
    svc_l = " | ".join(svcs).lower()
    text = "%s\n%s" % (s.get("title") or "", s.get("abstract") or "")

    found = {}
    for key, _t, dtopics, dareas, dsvcs, dkws in dom:
        sig = []
        if topics & dtopics:
            sig.append("facet:topic")
        if areas & dareas:
            sig.append("facet:area")
        if any(x in svc_l for x in dsvcs):
            sig.append("facet:service")
        if any(k.search(text) for k in dkws):
            sig.append("keyword")
        if sig:
            found[key] = sig
    return found, topics, areas, svcs


def score(s, found, svcs, facets):
    text = "%s\n%s" % (s.get("title") or "", s.get("abstract") or "")
    svc_l = " | ".join(svcs).lower()
    parts, concerns = {}, []

    hits = [p for p in PRIORITY_SERVICES if p.lower() in svc_l]
    if hits:
        parts["priority_service"] = WEIGHTS["priority_service"] * min(len(hits), 3)

    for rx, label in PRIORITY_CONCERNS:
        if re.search(rx, text, re.I):
            concerns.append(label)
    if concerns:
        parts["priority_concern"] = (WEIGHTS["priority_concern"]
                                     * min(len(concerns), 3))

    core = [k for k in found if k in CORE_DOMAINS]
    if core:
        parts["domain_core"] = WEIGHTS["domain_core"] * min(len(core), 3)

    lv = s.get("lv")
    lvl = facets["Level"][lv] if isinstance(lv, int) and lv < len(facets["Level"]) else ""
    if re.match(r"^(300|400|500)", lvl or ""):
        parts["level_advanced"] = WEIGHTS["level_advanced"]

    ty = s.get("ty")
    typ = facets["Type"][ty] if isinstance(ty, int) and ty < len(facets["Type"]) else ""
    if typ in TECHNICAL_FORMATS:
        parts["format_technical"] = WEIGHTS["format_technical"]
    elif typ in SHALLOW_FORMATS:
        parts["format_shallow"] = WEIGHTS["format_shallow"]

    total = max(0, min(100, int(round(100.0 * sum(parts.values()) / MAX_RAW))))
    return total, parts, sorted(set(concerns)), hits, typ, lvl


def audit_rules(facets):
    """A rule naming a facet value that does not exist can never fire."""
    dead = []
    for key, _t, topics, areas, _s, _k in [
            (d[0], d[1], set(d[2]), set(d[3]), d[4], d[5]) for d in DOMAINS]:
        for t in topics:
            if t not in facets["Topic"]:
                dead.append((key, "Topic", t))
        for a in areas:
            if a not in facets["Area of Interest"]:
                dead.append((key, "Area of Interest", a))
    return dead


def canary(facets, dom):
    """A classifier that cannot fail is worse than no classifier."""
    fake = {"title": "Cutting EBS spend with gp3 and unattached volume cleanup",
            "abstract": "Right-sizing, snapshot governance and Graviton.",
            "tp": [], "ai": [], "sv": [], "lv": None, "ty": None}
    found, _t, _a, svcs = classify(fake, facets, dom)
    assert "ebs-storage" in found, found
    assert found["ebs-storage"] == ["keyword"], found["ebs-storage"]
    sc, parts, concerns, _h, _ty, _lv = score(fake, found, svcs, facets)
    assert sc > 0 and "priority_concern" in parts, (sc, parts)
    assert any("gp3" in c for c in concerns), concerns
    blank = {"title": "Welcome reception", "abstract": "", "tp": [], "ai": [],
             "sv": [], "lv": None, "ty": None}
    f2, _t, _a, s2 = classify(blank, facets, dom)
    assert not f2, f2
    assert score(blank, f2, s2, facets)[0] == 0
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit", action="store_true")
    ap.add_argument("--top", type=int, default=0)
    args = ap.parse_args()

    with io.open(SRC, encoding="utf-8") as f:
        data = json.load(f)
    facets = data["facets"]
    dom = compiled()

    dead = audit_rules(facets)
    if dead:
        print("DEAD RULES -- these facet values are not in the catalog, so "
              "the rule can never fire:")
        for k, kind, v in dead:
            print("    %-28s %-18s %s" % (k, kind, v))
        return 1
    canary(facets, dom)

    rows = []
    per_domain = collections.Counter()
    inferred_only = collections.Counter()
    unclassified = []
    for s in data["sessions"]:
        found, topics, areas, svcs = classify(s, facets, dom)
        sc, parts, concerns, hits, typ, lvl = score(s, found, svcs, facets)
        assert sc == max(0, min(100, int(round(
            100.0 * sum(parts.values()) / MAX_RAW))))
        if not found:
            unclassified.append(s)
        for k, sig in found.items():
            per_domain[k] += 1
            if sig == ["keyword"]:
                inferred_only[k] += 1
        rows.append({
            "base": s["base"], "codes": s["codes"],
            "deliveries": s["deliveries"],
            "title": s["title"], "abstract": s["abstract"],
            "type": typ or None, "level": lvl or None,
            "duration_min": s.get("len"),
            "services": svcs, "topics": sorted(topics),
            "areas": sorted(areas),
            "domains": {k: v for k, v in sorted(found.items())},
            "inferred_only": sorted(k for k, v in found.items()
                                    if v == ["keyword"]),
            "relevance": sc, "score_parts": parts,
            "priority_concerns": concerns,
            "priority_services": hits,
            "slots": s.get("slots") or [],
            # Nothing below is known yet. re:Invent recordings and slides
            # publish in the weeks after the event, so these stay null and
            # the portal must show them as absent, not as researched.
            "recording_url": None,
            "materials_url": None,
            "evidence": "catalog-description-only",
            "validated_at": None,
        })

    dom_titles = {d[0]: d[1] for d in DOMAINS}
    print("unique sessions classified: %d" % len(rows))
    print("\n%-34s %6s %9s" % ("DOMAIN", "COUNT", "KEYWORD-ONLY"))
    for key, title in [(d[0], d[1]) for d in DOMAINS]:
        print("  %-32s %6d %9d"
              % (title, per_domain[key], inferred_only[key]))
    empty = [dom_titles[d[0]] for d in DOMAINS if per_domain[d[0]] == 0]
    if empty:
        print("\nNO SESSIONS MATCHED (a domain nobody can browse): %s"
              % "; ".join(empty))

    print("\nsessions matching no domain: %d" % len(unclassified))
    for s in unclassified[:8]:
        print("    %-12s %s" % (s["base"], (s["title"] or "")[:70]))

    band = collections.Counter()
    for r in rows:
        band["80+" if r["relevance"] >= 80 else
             "60-79" if r["relevance"] >= 60 else
             "40-59" if r["relevance"] >= 40 else
             "1-39" if r["relevance"] > 0 else "0"] += 1
    print("\nRELEVANCE BANDS")
    for k in ("80+", "60-79", "40-59", "1-39", "0"):
        print("  %-6s %5d" % (k, band[k]))

    if args.top:
        print("\nTOP %d BY RELEVANCE" % args.top)
        for r in sorted(rows, key=lambda x: -x["relevance"])[:args.top]:
            print("  %3d  %-11s %-58s %s"
                  % (r["relevance"], r["base"], (r["title"] or "")[:58],
                     ",".join(r["priority_concerns"])[:40]))

    if args.audit:
        return 0

    rows.sort(key=lambda r: (-r["relevance"], r["base"]))
    payload = {
        "generated": datetime.datetime.now(datetime.timezone.utc)
                     .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "data/reinvent/unique-sessions.json",
        "captured": data.get("captured"),
        "catalog_entries": data.get("catalog_entries"),
        "unique_sessions": data.get("unique_sessions"),
        "duplicates_removed": data.get("duplicates_removed"),
        "domains": [{"key": d[0], "title": d[1],
                     "count": per_domain[d[0]],
                     "keyword_only": inferred_only[d[0]]} for d in DOMAINS],
        "weights": WEIGHTS,
        "unclassified": len(unclassified),
        "relevance_bands": dict(band),
        "evidence_note": ("Every session here is classified from the catalog "
                          "entry alone. Recordings and materials publish after "
                          "the event, so recording_url and materials_url are "
                          "null and no session is claimed as verified against "
                          "a recording."),
        "sessions": rows,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("\nwrote %s" % os.path.relpath(OUT, ROOT))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
