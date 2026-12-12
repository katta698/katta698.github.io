# AWS Daily Intelligence — backlog and change log

A running record of every AWS change ranked during a daily run, whether or not
it became a post. One post ships per day; everything else lands here.

**Why this exists.** The AWS What's New feed only returns about a week of
items. Anything ranked but not written silently ages out of the feed and is
lost. This file is the durable reference — both a to-write queue and a log of
what changed and when.

**Status values:** `#N` a post shipped · `open` still worth writing ·
`aged out` no longer current, kept for reference · `skipped` filtered out
deliberately.

**Maintenance.** Add the day's full ranking after each run. Check this file
before picking a topic — a held item can beat the day's news, and anything
approaching a week old is about to become unwritable.

## A missed daily slot is not missed coverage

Set 2026-08-16, corrected the same day after the first version of this rule got
it wrong.

**The weekly roundup already covers every announcement in its date range.** Its
inventory is built from the raw feed for those dates, so nothing in the window
can be absent from it. When a daily slot takes a held item instead of the day it
was due to cover, that day's news is still in the roundup — what it does not get
is a *deep-dive*.

So there is no gap to fill and no catch-up to publish. The items simply stay in
this file as `open`, and compete for a future daily slot on their merits like
anything else held here.

**What went wrong the first time this was written.** Post #11 took Thursday's S3
announcement into Saturday's slot, leaving Friday 14 August without a deep-dive.
That was recorded here as news needing to be "folded into Saturday's post" — but
weekly #2 had already published that morning, covering 10–14 August, and it
carried Managed Dashboards in both its analysis and its inventory. The news was
never uncovered. Only the deep-dive was missing.

**Never move an item into a later roundup to compensate.** Each roundup covers a
distinct date range, so a 14 August item cannot appear in the roundup for 17–21
August. That is the never-repeat rule in CLAUDE.md, and it is what stops the
series quietly recycling old news.

**Tuesday always starts clean.** Tuesday covers Monday and carries nothing owed
from the week before.

---

## Cadence: five posts, Tuesday to Saturday

Fixed on 2026-08-14. **AWS publishes Monday to Friday, so there are five news
days and there should be five posts.** Each one covers the previous weekday:

| Post publishes | Covers |
| --- | --- |
| Tuesday | Monday |
| Wednesday | Tuesday |
| Thursday | Wednesday |
| Friday | Thursday |
| Saturday | Friday |

**There is no Monday post.** A Monday post has no news of its own: the weekend
is empty, and the previous Friday is already covered by Saturday's post. The
only things it can do are cover stale news, cover nothing, or flush the
backlog. The first is what happened — post #1 published Monday 3 August
covering 30 July news, three days stale, and then fell outside the weekly
roundup's window and had to be linked separately as an orphan. Week two dropped
Monday without anyone deciding to, and settled on this shape by itself.

**Saturday rather than Monday for Friday's news, and this is the part that
matters.** Both Tue–Sat and Mon–Fri are five posts; the difference is where
Friday's news lands. The weekly roundup publishes Saturday covering Monday to
Friday, and it links every daily published to that point. If Friday's daily
waits until Monday, the Saturday roundup discusses an announcement whose
deep-dive does not exist yet — the orphan problem again, in the other
direction. Publishing Friday's daily on Saturday puts it alongside the roundup
that links it.

**The load this creates, and what to cut.** Saturday carries three posts:
architecture, daily and weekly. Monday carries one, architecture only. If a
Saturday is too full, cut the **architecture** post — the roadmap has no date
attached to it and slipping a day costs nothing. Do not cut the daily: it is
the only one with a news window that closes, and the weekly depends on it
existing.

**A quiet day still gets a post, a quiet week still gets a roundup — but
neither gets padding.** If a day produces nothing worth a deep-dive, take the
strongest held item from this file rather than writing up something thin. That
is what the backlog is for. See the never-repeat rules in CLAUDE.md.

---

## 4 December 2026 - the 1-2 December database window, covered by post #96

No new What's New items on 3 December, so the daily took the database and
analytics cluster from 1 and 2 December as a consolidation, the same shape as
#95 did for Ops Agent. Two of the seven were already deep-dived (#93 Athena on
DuckDB, #94 Aurora branching) and are linked rather than repeated; the other
five are covered here and their rows above are updated to `#96`.

| Item | Service | Status | Importance | Link |
| --- | --- | --- | --- | --- |
| Extension for DuckDB - run Redshift SQL from a local DuckDB session, results as DuckDB relations joinable with local Parquet and CSV. Apache 2.0, not a preview | Redshift | #96 | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/amazon-redshift-duckdb-extension/) |
| Serverless express configuration - SQL in about 2 seconds, no compute or networking setup, nothing paid while idle, not a preview | Redshift | #96 | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/redshift-serverless-express-configuration/) |

**The finding, for the weekly.** The two DuckDB announcements point in opposite
directions and disagree on which dialect you write: Athena runs DuckDB on AWS and
expects DuckDB SQL, while the Redshift extension runs DuckDB on your machine and
expects Amazon Redshift SQL. Adopting both, plus unported Athena v3 queries,
means holding three dialects. The extension and express configuration are also
the only two items in the set that are not previews.

**Still open from the week:** AI Factories frontier models on-premises, SES
Global Shared Delivery, CloudWatch Profiles and Observations previews, EC2 at
the edge, EBS TRIM.

## 3 December 2026 - 2 December news, covered by post #95

Post #95 is a consolidation rather than a single-item deep dive: seven of the day's
thirteen What's New items were AWS Ops Agent, so the post covers the rename and all
seven together, against the pricing page and the user guide's feature-availability
table. The five Aurora previews from the same day were covered by #94 and remain
`open` in the section below.

| Item | Service | Status | Importance | Link |
| --- | --- | --- | --- | --- |
| Rename from AWS DevOps Agent, plus networking, AI workload ops, FinOps and architecture domains | Ops Agent | #95 | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-ops-agent-adds-domain-expertise/) |
| Code change risk analysis GA - free through 2 February 2027, then per agent-second | Ops Agent | #95 | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/ops-agent-code-change-analysis/) |
| Well-Architected optimization integration - an AWS Support service, Business+ or Enterprise | Ops Agent | #95, #97 | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/well-architected-optimization/) |
| Ops Agent for FinOps across an Organization - preview, N. Virginia only | Ops Agent | #95 | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-ops-agent-finops/) |
| Ops Agent for networking - preview, 10 Regions | Ops Agent | #95 | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/announcing-AWS-ops-agent-for-networking-preview/) |
| Constellations for cross-team incident response - a lead Agent Space engages members autonomously | Ops Agent | #95 | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-ops-agent-constellations/) |
| Directed mitigation plans - the agent executes inside an allowlist, with approval | Ops Agent | #95 | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-ops-agent-directed-mitigation-plans/) |

**Why one post for seven items.** Ranked individually, each of the seven is a Medium
that loses to the Aurora previews. Read together they are one product with nine
different availability footprints, a support-plan gate and a dated pricing cliff -
which no single announcement states. The consolidation is the finding.

**Still open from 2 December:** Aurora S3 Tables zero-ETL, Aurora cluster groups,
Aurora data groups, AI Factories frontier models on-premises, SES Global Shared
Delivery.

**Still held by agreement:** EBS TRIM and EC2 at the edge.

## 2 December 2026 - same-day news, covered by post #94

13 What's New items, 1 News Blog post, 3 security bulletins and 1 Cloud Operations
blog post. Written same-day rather than a day behind, because the day-two keynote
(Swami Sivasubramanian, Data and AI) was the context for the Aurora cluster.
The day splits almost entirely into two clusters: five Aurora previews and seven
AWS Ops Agent announcements.

| Item | Service | Status | Importance | Link |
| --- | --- | --- | --- | --- |
| Database branching, preview - isolated copy-on-write branches per developer, agent and pull request, with no merge path back | Aurora | #94 | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/aurora-postgresql-branching-preview/) |
| S3 Tables integration, preview - continuous replication to Apache Iceberg within minutes, no pipelines | Aurora | #96 | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/aurora-postgresql-s3-tables-preview/) |
| AI Factories bring Anthropic and OpenAI models to customers' own data centers | AI Factories | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/ai-factories-frontiermodels-on-premises/) |
| Code change risk analysis GA | Ops Agent | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/ops-agent-code-change-analysis/) |
| Database cluster groups, preview - many clusters as one, single routing endpoint, consistent point-in-time restore (MySQL 8.4) | Aurora | #96 | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/announcing-database-cluster-groups-amazon-aurora-mysql-preview/) |
| Data groups, preview - per-tenant KMS key, independent restore and second-scale tenant moves in a shared cluster | Aurora | #96 | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/amazon-aurora-data-groups/) |
| Domain expertise for networking, AI workload ops, FinOps and architecture - networking and FinOps preview, the other two GA | Ops Agent | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-ops-agent-adds-domain-expertise/) |
| Ops Agent for networking, preview, 10 Regions | Ops Agent | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/announcing-AWS-ops-agent-for-networking-preview/) |
| Ops Agent for FinOps now works across an Organization - preview, N. Virginia only | Ops Agent | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-ops-agent-finops/) |
| Constellations for cross-team incident response | Ops Agent | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-ops-agent-constellations/) |
| Directed mitigation plans to speed up incident response | Ops Agent | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-ops-agent-directed-mitigation-plans/) |
| Well-Architected optimization integration | Ops Agent | #97 | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/well-architected-optimization/) |
| Global Shared Delivery for deliverability across Regions | SES | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/amazon-ses-global-shared-delivery/) |

**The rename worth noting:** AWS DevOps Agent is now AWS Ops Agent, and seven of the
day's thirteen items are that product. A single post on the rename plus what moved to
GA is the stronger shape than any one of the seven alone.

**Security bulletins:** CVE-2026-141517, improper resolution of path equivalence in
the containment of Strands Box on macOS - reissued the same day as a CORRECTION, so
read the corrected bulletin. And CVE-2026-142134, uncontrolled search path element in
the workflow linting tools in the AWS HealthOmics MCP Server.

**Still held by agreement:** EBS TRIM and EC2 at the edge.

## 2 December 2026 - 1 December news, covered by posts #92 and #93

34 What's New items on 1 December, plus 3 News Blog posts, 2 security bulletins
and 1 Security Blog post. Two deep-dives taken from the same day because the
window carried two unrelated items worth one each.

| Item | Service | Status | Importance | Link |
| --- | --- | --- | --- | --- |
| AI cost governance: AI cost budgets for Bedrock, Kiro and Quick, alerts within minutes, Bedrock blocking via SCP | Billing and Cost Management | #92 | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/ai-cost-governance/) |
| Athena powered by DuckDB, preview - a different SQL dialect, not an engine version bump | Athena | #93 | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/amazon-athena-now-powered-by-duckdb) |
| Agent and workload identity (preview) | IAM | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-iam-agent-workload-identity/) |
| Agent and workload identity support (preview) | EKS | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/eks-supports-iam-for-agents-preview/) |
| Bedrock Gateway and smart routing, gated preview - the only per-user spend enforcement | Bedrock | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/amazon-bedrock-gateway-smart-routing-gated-preview/) |
| AWS Assurance GA - AI-powered continuous compliance monitoring and audit readiness | Assurance | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-assurance-ga/) |
| Credential Daemon preview, on-host credentials management | IAM | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-credential-daemon/) |
| AWS Context GA, and Quick consuming agent context from it | Context / Quick | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-context-is-now-generally-available/) |
| Agent Registry fleet view for centralized agent governance | Agent Registry | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-agent-registry-fleet-view-governance/) |
| Redshift extension for DuckDB - warehouse scale from local SQL | Redshift | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/amazon-redshift-duckdb-extension/) |
| Redshift Serverless express configuration - SQL within seconds, no setup | Redshift | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/redshift-serverless-express-configuration/) |
| Service-affiliated operating mode GA | Private CA | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/private-ca-service-affiliated-mode/) |
| AWS Greenlight, preview | Greenlight | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-greenlight-preview) |

**Not individually ranked.** The Continuum family shipped six announcements the
same day (software supply chain, agents, web app, threats, continuous
penetration testing GA, and an OpenAI Daybreak integration), and the AgentCore
and Bedrock model announcements another seven (Ergo harness and open weights,
Strands Box runtime, third-party guardrails in policy, per-agent cost
visibility, Claude Managed Agents preview, and the OpenAI Daybreak models).
AgentCore cost visibility and third-party guardrails are already held as `open`
in the section below. Weekly Intelligence #18 carries the complete inventory.

**Instance launches not individually ranked:** X9gdz high-frequency Graviton5,
I9g and I9ge, X9g and X9gd, C9gn preview, P7-VeraRubin UltraServers and P7-Rubin
GA, and M6 and M5 Pro Mac previews.

**Still held by agreement:** EBS TRIM and EC2 at the edge.

## 30 November - 1 December 2026 - re:Invent, covered by posts #89, #90 and #91

93 announcements in the 28 November to 1 December window. Nothing at all for
Lambda, Nitro or Trainium in those four days; Kiro appeared only inside a Quick
announcement.

| Item | Service | Status | Importance | Link |
| --- | --- | --- | --- | --- |
| Adaptive Volumes - charge for storage used, not provisioned (gp3a, io2a) | EBS | #89 | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/ebs-adaptive-volumes) |
| Multi-Availability Zone volumes, RPO zero, manual failover | EBS | #90 | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/ebs-multi-az-volumes) |
| Agent experiments, agent cost and SLOs | CloudWatch Omni | #91 | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/cloudwatch-omni-agent-observability-v2/) |
| TRIM for all volume types, to cut snapshot storage cost | EBS | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/ebs-trim-command-all-volume-types/) |
| Gated preview of EC2 at the edge | EC2 | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/announces-amazon-ec2-at-the-edge-preview/) |
| Profiles (preview) | CloudWatch | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-cloudwatch-profiles-preview/) |
| Observations for proactive incident detection (preview) | CloudWatch | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/cloudwatch-observations-preview/) |
| AgentCore cost visibility per agent and fleet, lower-cost evaluations | Bedrock | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/bedrock-agentcore-cost-visibility/) |
| Third-party guardrails in AgentCore policy | Bedrock | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/bedrock-agentcore-third-party-guardrails/) |
| Stateful guardrails, gated preview | Bedrock Guardrails | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/bedrock-guardrails-stateful-preview/) |
| P7-VeraRubin UltraServers and P7-Rubin instances GA | EC2 | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/ec2-p7-verarubin-ultraservers-p7-rubin-ga/) |
| Omni integrates with PagerDuty | CloudWatch | open | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-cloudwatch-omni-pagerduty/) |

**Held for tomorrow by agreement:** EBS TRIM and EC2 at the edge.

**Instance launches not individually ranked:** X9gdz, I9g and I9ge, X9g and X9gd,
C9gn preview, M9i preview, C9a preview, U8inh High Memory, and M6 and M5 Pro Mac
previews. Weekly Intelligence #18 will carry the complete inventory.

## 27 November 2026 - covered by post #88

| Item | Service | Status | Importance | Link |
| --- | --- | --- | --- | --- |
| Basic OpenTelemetry enrichment for vended metrics, no additional cost | CloudWatch | #88 | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-cloudwatch-opentelemetry-enrichment/) |
| Neptune Graph Sessions - graphs that scale to zero and resume, for agents | Neptune | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-neptune-graph-sessions-generally-available) |
| Timestream for InfluxDB 3 heterogeneous clusters | Timestream | open | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/influxdb-heterogeneous-cluster/) |

## 23-27 November 2026 - full window inventory

Weekly Intelligence #17 carries the complete 62-item inventory for this window,
built from the raw What's New feed with every link verified. Rather than
duplicate it here, treat that post as the durable record for these five days:
`posts/weekly-017-23-27-november-2026.html`.

Still open and worth writing from this window, ranked:

| Item | Service | Status | Importance | Link |
| --- | --- | --- | --- | --- |
| Elastic Load Balancing for Envoy, GA | ELB | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/elastic-load-balancing-for-envoy-generally-available) |
| Client IP preservation for NLBs with TLS listeners | Global Accelerator | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/global-accelerator-client-ip-nlb-tls/) |
| Simplified pricing | WAF | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/aws-waf-introduces-simplified-pricing/) |
| Automated discovery and protection for LLM, MCP and A2A endpoints via Bedrock Guardrails | WAF | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/waf-ai-endpoint-discovery-protection/) |
| 206 new resource types | CloudFormation | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/cloudformation-coverage-expansion/) |
| Configurable sign-in duration up to 90 days | AWS Sign-In | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/configurable-aws-sign-in-duration/) |
| Suspending EC2 Auto Scaling processes during a deployment | CodeDeploy | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/aws-codedeploy-suspend-asg-processes/) |
| Capacity Blocks for ML search across instance types and Regions | EC2 | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/ec2-capacity-blocks-ml-flex-search/) |
| HTTP/2 for connections to origins | CloudFront | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/01/amazon-cloudfront-http2-origins/) |
| Automation of operational tasks in Azure and Google Cloud | Systems Manager | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/systems-manager-multicloud-automation/) |
| Runtime reachability analysis for ECR and EC2 findings | Inspector | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/inspector-runtime-reachability/) |
| Observability data published to S3 Tables | OpenSearch | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-opensearch-service-publish-s3-tables) |
| CloudFormation and console support for snapshots, clones and replication | FSx for NetApp ONTAP | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-fsx-for-netapp-ontap-additional-resources/) |
| Default cryptographic key in SSM Agent instance registration on Windows Server AMIs | SSM Agent | open | High (security) | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-197-aws/) |

**No EBS or EBS snapshot announcements in this window.** Recorded deliberately:
an empty domain is information, not a gap in the inventory.

## 25 November 2026 - covered by posts #86 and #87

| Item | Service | Status | Importance | Link |
| --- | --- | --- | --- | --- |
| Trusted identity propagation extended to IAM federation and IAM Roles Anywhere, plus outbound identity federation | IAM | #86 | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/aws-iam/) |
| Orchestrating MicroVMs with durable functions, developer preview | Lambda | #87 | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/lambda-durable-microvm/) |

Not a complete inventory for the day - this section records the item ranked and
written. The What's New feed holds roughly a week, so anything else from 25
November needs recovering by search if it is wanted later.

## 20 November 2026 - covered by posts #82 and #83

74 announcements this day, the heaviest of the pre-re:Invent wave.

| Item | Service | Status | Importance | Link |
| --- | --- | --- | --- | --- |
| CloudWatch metrics for VPC resources | VPC Lattice | #82 | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/vpc-lattice-cloudwatch-metrics/) |
| Data quality monitoring for catalogs and databases | Glue Data Catalog | #83 | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/glue-catalog-data-quality-monitoring/) |
| Default stacks per account quota raised to 300,000 | CloudFormation | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/cloudformation-stacks-per-account-quota/) |
| Read request rate raised to at least 11,000 GET/HEAD per second | S3 | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-s3-increases-read-request-rate/) |
| T9g instances on Graviton5 | EC2 | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/ec2-t9g-instances-ga/) |
| Availability Zone affinity routing | Route 53 | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/route-53-affinity-routing/) |
| Automated Internet firewall, public preview | Network Firewall | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/network-firewall-automated-internet/) |

## 16-18 November 2026 - recovered after the What's New feed truncated

The 100-item feed had rolled past these days by Saturday. Recovered by search and
confirmed against each announcement's own posted date, scoped to the services this
series tracks, so this list is not a complete inventory of those three days.

| Date | Item | Service | Status | Link |
| --- | --- | --- | --- | --- |
| 16 Nov | Associate additional KMS keys with snapshots | EBS | #77 | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/ebs-snapshots-associate-kms-keys/) |
| 16 Nov | Hybrid search combining vector and full text | S3 Vectors | open | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/s3-vectors-hybrid-search/) |
| 16 Nov | Runtime instances in six more Regions | Bedrock AgentCore | open | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/agentcore-aws-regions/) |
| 17 Nov | Queues for Kinesis Data Streams | Kinesis | #78 | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/kinesis-data-streams-queues/) |
| 17 Nov | Resource context shared with firewalls | Transit Gateway | open | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/transit-gateway-firewall-context-sharing/) |
| 17 Nov | C8gn instances in Israel (Tel Aviv) | EC2 | open | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-ec2-c8gn/) |
| 18 Nov | Customer-managed runtimes | Lambda | #79 | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/aws-lambda-customer-managed-runtimes/) |
| 18 Nov | GPU instances on Lambda Managed Instances | Lambda | open | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/aws-lambda-gpu-managed-instances/) |
| 18 Nov | Network path performance monitors for VPC | CloudWatch | open | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/cloudwatch-network-path-monitoring/) |

## 19 November 2026 - covered by posts #80 and #81

Two announcements from the same day, written as separate posts.

| Item | Service | Status | Importance | Link |
| --- | --- | --- | --- | --- |
| Performance status checks and new EC2 Detailed Monitoring utilization metrics | EC2 | #80 | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/ec2-performance-status-checks/) |
| Resource and account tags in Health events | AWS Health | #81 | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/aws-health-supports-tags/) |

Dated sections for posts #72 to #79 were not recorded at the time and are not
reconstructed here; those posts are the record of what was covered.

## 6 November 2026 — covered by post #71

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Individual strings in SUPER to 16,000,000 bytes, from 65,535. The finding is that the parameter turns on three things and the docs name a fourth it explicitly does not: CREATE TABLE with VARCHAR(MAX) still creates VARCHAR(65535), so SUPER is the only durable home for a large string. The opt-in also needs a cluster reboot and cannot be reset once set | Amazon Redshift | **#71** | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-redshift-expands-super-to-16-million-bytes/) |
| An organization-wide SBOM inventory for compute resources. The first AWS-native answer to whether you are affected by a given CVE that does not start with a spreadsheet, and worth a post on what it actually covers, since its value is entirely a coverage question | AWS Security Hub | open | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/security-hub-sbom-inventory/) |
| Capacity Blocks for ML upfront fees now amortised across each reservation. Changes the shape of a bill rather than its total, which silently invalidates a dashboard built on last month's line items | Cost Explorer / CUR 2.0 | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-ec2-capacity-blocks-ml/) |
| Catalog-vended credentials in Apache Iceberg REST catalog federation | AWS Glue Data Catalog | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/glue-catalog-vended-credentials-iceberg/) |
| Capacity Blocks and interruptible Capacity Reservations in Capacity Reservation Resource Groups, GovCloud (US). Pairs with arch #106 on a resource group as an action target | Amazon EC2 | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/capacity-reservation-resource-groups-support-in-aws-govcloud-regions) |
| Kimi K3.1 Pro (Highspeed) now available on Amazon Bedrock | Amazon Bedrock | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/moonshot-ai-kimi-k3-1-pro-on-amazon-bedrock) |
| Agent Registry is now generally available in AWS GovCloud (US-West) Region | Bedrock AgentCore | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/aws-agent-registry-govcloud-us-west/) |
| Amazon MSK Replicator is now available in AWS GovCloud (US-East, US-West) Regions | Amazon MSK | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-msk-replicator-additional-aws-regions) |
| Amazon Simple Email Service is now available in six new AWS Regions | Amazon SES | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-simple-email-service-new-aws-regions/) |
| AWS Elemental MediaConvert adds a native integration with AWS Elemental Inference Smart Subtitles | AWS Elemental MediaConvert | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/mediaconvert-elemental-smart-subtitles/) |

10 announcements.

**Covered in weekly #14.** The 2–6 November window is now closed and written up as AWS Weekly
Intelligence #14, with all 60 What's New announcements inventoried and every link verified 200.
Dailies #67–#71 covered one announcement from each of the five working days, so nothing needed
reconciling across the window edge. The week's spine was visibility: six separate launches, in six
services, each adding a way to enumerate something you already owned.

---

## 5 November 2026 — covered by post #70

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Bulk writes from S3 into an existing table on a path that consumes no table capacity. The finding is that the capacity claim is precisely scoped and four other things still feel the write: streams at the operation's write rate, absent metrics, bypassed DAX, and one CloudTrail event for the whole operation | Amazon DynamoDB | **#70** | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-dynamodb-now-supports-bulk-put-items/) |
| Automatic revocation checking via CRL distribution points. Closes a real gap, because revocation previously depended on somebody remembering to upload the CRL and a revoked certificate stayed usable until they did. The week's one item that shuts a live hole rather than improving visibility into one | IAM Roles Anywhere | open | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/iam-roles-anywhere-cdp/) |
| A CloudWatch metric for which instances still allow IMDSv1. Tiny launch, outsized value: it turns a belief that the IMDSv2 migration finished into a number, where the honest answer previously needed a Config rule somebody set up or a script walking every account | Amazon EC2 | open | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/ec2-imdsv1enabled-cloudwatch-metric/) |
| 192,000 metadata IOPS on Intelligent-Tiering, 16x the previous 12,000. Metadata IOPS is the limit that bites on training sets of millions of small files, and this lands on the tier that exists to be cheap | Amazon FSx for Lustre | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-fsx-for-lustre-intelligent-tiering-16x-higher-metadata-iops) |
| 13 new parameter data types that validate values on create and update. Validation at write time is the right place for it: a malformed parameter found at deploy time is a deploy failure, and found at run time it is an incident | Systems Manager | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/aws-ssm-parameter-store-allows-organization-validation-with-new-data-types/) |
| 99.99% monthly uptime SLA for the Plus feature plan, up from 99.9%. An order of magnitude less permitted downtime, tied to a paid tier | Amazon Cognito | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-cognito-sla-update/) |
| Agent traces including OpenTelemetry. The item with real operational weight this day, because agent debugging has had no standard telemetry story | Amazon OpenSearch Service | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-opensearch-service-support-traces) |
| Kerberos authentication against self-managed Active Directory, joining DB instances directly | Amazon RDS for Oracle | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/rds-oracle-kerberos-self-managed-ad/) |
| Higher default quotas for running executions and API request rates on durable functions | AWS Lambda | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/lambda-durable-functions-default-quotas/) |
| IAM Identity Center multi-Region replication, so Studio domains can sit in a different Region from the IdC instance's primary. Removes a genuine architectural constraint | Amazon SageMaker AI | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-sagemaker-ai-studio-iam/) |
| Web Answer reaches general availability | Bedrock AgentCore | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/web-answer-amazon-bedrock/) |
| AWS Interconnect - last mile announces new metro in Northern Virginia, USA | AWS Interconnect | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/interconnect-last-mile-northern-virginia/) |
| AWS Network Load Balancer is now available in the AWS Phoenix Local Zone | Network Load Balancer | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-nlb-available-phx-local-zone/) |
| AWS Security Hub Network Scanning now available in AWS GovCloud (US) | AWS Security Hub | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/security-hub-network-scanning-govcloud/) |
| AWS CodeConnections is now available in the AWS GovCloud (US-West) Region | AWS CodeConnections | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/aws-codeconnections-govcloud-west/) |
| AWS WAF AI traffic monetization now supports fiat payouts through Stripe | AWS WAF | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/aws-waf-stripe-fiat-payouts/) |
| Renamed to the AWS assistant in the console and Console Mobile Apps. Housekeeping | Amazon Q Developer | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/q-developer-renamed-aws-assistant/) |

17 announcements.

---

## 4 November 2026 — covered by post #69

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Real-time supportability checks and capacity fulfilment metrics. The finding is that a supportability score is an assessment and not a reservation, so a High score guarantees nothing about capacity being there when you launch | Amazon EC2 | **#69** | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/ec2-capacity-manager-supportability-and-fulfillment/) |
| Related resources now shown for all resource types in EC2, VPC and Global View. Previously partial, which meant an absent relationship told you nothing: the same completeness problem arch #105 covered for Resource Explorer | Amazon EC2 / VPC | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/ec2-vpc-related-resources-all-types/) |
| Managed migration of Apache Hive tables to Apache Iceberg. The Iceberg consolidation continues at roughly one announcement a week | Amazon S3 Tables | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-s3-tables-managed-migration-hive-to-iceberg/) |
| Cost allocation tag support | Amazon MWAA | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-mwaa-cost-allocation-tags/) |
| json-file log driver on Managed Instances, plus log driver volumes for Managed Daemons | Amazon ECS | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-ecs-managed-instances-json-file-log-driver/) |
| Option groups copied alongside cross-Region snapshot copies. The quiet improvement, because copying a snapshot without its option group has been a long-standing way to discover at restore time that your options are gone | Amazon RDS for Oracle | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-rds-oracle-cross-region-snapshot-copy-option-group/) |
| Last mile in preview with Equinix. The more interesting of the week's two Interconnect items, because a partner integration changes who can sell it | AWS Interconnect | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/interconnect-last-mile-preview-equinix/) |
| OIDC authentication for Google Cloud Storage and Azure Blob Storage locations in Enhanced mode | AWS DataSync | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/datasync-enhanced-oidc-google-azure/) |
| Amazon DocumentDB (with MongoDB compatibility) is now available in the Asia Pacific (Taipei) and Asia Pacific (New Zealand) Regions | Amazon DocumentDB | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-documentdb-mongodb-compatibility-asia-pacific-taipei-new-zealand-regions/) |
| Amazon Connect Customer now shows associated cases in contact records | Amazon Connect | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-connect-cases-contact-records/) |
| RHEL 10, Rocky 10 and Ubuntu 26.04 Bundles for WorkSpaces | Amazon WorkSpaces | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/rhel-10-rocky-10-ubuntu-26-04-workspaces/) |

11 announcements.

---

## 3 November 2026 — covered by post #68

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| 10 additional resource types including ElastiCache and QuickSight. The finding is that recording a new type is a pricing decision as much as a coverage one, because periodic configuration items cost four times continuous ones | AWS Config | **#68** | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/aws-config-new-resource-types) |
| Bearer token authentication with API keys for sending OpenTelemetry traces to the X-Ray OTLP endpoint | Amazon CloudWatch | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-cloudwatch-api-keys-opentelemetry/) |
| Latest Cumulative Update and GDR updates | Amazon RDS for SQL Server | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-rds-supports-latest-cumulative-update-gdr-microsoft-sql-server/) |
| Argo CD Notifications in the EKS Argo CD Capability | Amazon EKS | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-eks-argo-cd-notifications) |
| Amazon Connect Customer lets agents pause and resume emails | Amazon Connect | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/connect-pause-resume-email/) |
| Amazon WorkSpaces for AI agents now supports Linux and Windows 11 cloud desktops | Amazon WorkSpaces | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/workspaces-ai-agents-linux-windows-11) |
| Amazon Connect Customer prefills the email address for new threads started from cases | Amazon Connect | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-connect-cases-email-addresses/) |
| AWS Transform for mainframe improves the reimagine modernization workflow | AWS Transform | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/aws-transform-mainframe-reimagine/) |
| Amazon RDS for Oracle now supports M8i and R8i instances in additional AWS Regions | Amazon RDS for Oracle | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/rds-oracle-m8i-r8i-instances-new-regions/) |

9 announcements.

---

## 2 November 2026 — covered by post #67

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| AMI vulnerability scanning without launching an instance. The finding is that Allowed AMIs governs which AMIs you may launch and not which you may build, so the control and the scan cover different populations | Amazon Inspector | **#67** | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/ec2-amis-scanned-through-inspector/) |
| Per-snapshot billing for RDS snapshots. A billing-model change on a resource most estates hold hundreds of, so it is worth half an hour before the next invoice rather than after it | Amazon RDS | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-rds-per-snapshot-billing/) |
| Queues for Apache Kafka in self-managed Kafka event source mappings, extending the queueing model beyond MSK to Confluent Cloud and self-run clusters | AWS Lambda | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/aws-lambda-queue-kafka-esm/) |
| MCP tools callable from customer experience flows through a new External Tool block. A contact flow with an extension point it did not have | Amazon Connect | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/connect-flows-mcp-tools/) |
| 28 CloudFront quotas now viewable, monitorable and increasable through Service Quotas | Amazon CloudFront | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/cloudfront-self-service-quotas/) |
| Updated text detection model, with better accuracy and multilingual table extraction | Amazon Textract | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/textract-text-detection-model/) |
| Haiku 5.5 now available on Kiro in AWS GovCloud (US) | Kiro | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/kiro-haiku-5-5-aws-govcloud-us/) |
| Amazon Quick on desktop now uses your organization's existing Amazon Quick sign-in | Amazon Quick | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-quick-desktop-organization-sign-in/) |
| Amazon Aurora MySQL 8.4.10 is now generally available | Amazon Aurora MySQL | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-aurora-mysql-8410-available/) |
| Amazon Aurora MySQL 3.14 (compatible with MySQL 8.0.46) is generally available | Amazon Aurora MySQL | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-aurora-mysql-314-available/) |
| Amazon Connect Customer now supports Cases and External Tool events in the Wait block | Amazon Connect | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/connect-wait-block-cases-tool-events/) |
| Amazon Textract now available in Asia Pacific (Tokyo) and Europe (Zurich) | Amazon Textract | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/11/textract-tokyo-zurich/) |
| Announcing AWS for Fluent Bit 3.0.0 based on Fluent Bit 4.1.1 | AWS for Fluent Bit | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2025/10/aws-fluent-bit-3-0-0-based-4-1-1) |

13 announcements.

---

## 30 October 2026 — covered by post #66

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Four Oracle options stop mandating automatic minor version upgrades. The finding is that the upgrade did not become optional, the obligation did — AWS pairs the freedom with a recommendation to keep applying minor versions for Oracle security fixes, and the documented reason to want it off is that a Multi-AZ engine upgrade takes both nodes at once | Amazon RDS for Oracle | **#66** | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/oracle-jvm-spatial-locator-olap-options-amvu-optional/) |
| Viewer ISP and post-quantum TLS details as two new optional origin headers. The third post-quantum item of the week and the one that signals the others are meant to be measured | Amazon CloudFront | open | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/cloudfront-viewer-isp-post-quantum-visbility/) |
| GPU partitioning for real-time endpoints — the inference-side sibling of Tuesday's ECS MPS item, and worth writing alongside it | Amazon SageMaker AI | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/sagemaker-gpu-partitioning/) |
| TLS 1.3 for data in transit on Provisioned clusters, through encryption policies | Amazon MSK | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-msk-tls/) |
| Automatic SDK integration for CloudFront distributions — removes a manual integration step for client-side WAF | AWS WAF | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-waf-automatic-sdk-integration-amazon-cloudfront/) |
| Consumer-group metrics for MSK, into Managed Prometheus and CloudWatch | Managed Prometheus | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/prometheus-collectors-msk-metrics/) |
| Versioning and aliasing for flows and flow modules, to deploy without disturbing live traffic | Amazon Connect | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/connect-flows-versioning-aliasing/) |
| OpenAI GPT-5.6 models on the bedrock-runtime endpoint with Responses, Converse and Chat Completions, in GovCloud (US) | Amazon Bedrock | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/bedrock-openai-runtime-govcloud/) |
| Daybreak Red from OpenAI for eligible customers in GovCloud (US-East) | Amazon Bedrock | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/openai-daybreak-red-govcloud-east/) |
| Web Search now available in GovCloud (US) | Kiro | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/kiro-web-search-aws-govcloud-us/) |
| In-progress emails saved automatically as drafts | Amazon Connect | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-connect-email-draft-save/) |
| Iceberg table optimization in US West (N. California) | AWS Glue Data Catalog | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/glue-data-catalog-optimizers-us-west-1/) |

Twelve announcements. RDS for Oracle won on the strength of the question it raises rather than the size
of the change: a safety default that the platform used to enforce is now yours to hold.

**Covered in weekly #13.** The 26–30 October window is now closed and written up as AWS Weekly
Intelligence #13, with all 62 What's New announcements inventoried and every link verified 200.
Dailies #62–#66 covered one announcement from each of the five working days, so nothing needed
reconciling across the window edge.

---

## 29 October 2026 — covered by post #65

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Workflows become MCP tools via Bedrock AgentCore Gateway. "Your agent decides when to run a workflow and what input to pass, and Step Functions runs each step exactly as you defined it." The finding is that the determinism is scoped to the inside of the workflow: all three execution models are exposed to a caller that can retry, and only Standard is exactly-once with idempotency keyed on the execution name | AWS Step Functions | **#65** | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/step-functions-workflows-ai-agent-tools/) |
| Cross-account management and cross-account backup in the AWS European Sovereign Cloud. Worth a look alongside arch #98 — cross-account copy is one of the two reasons AWS names for exempting backup roles from the EBS snapshot deny policy | AWS Backup | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-backup-cross-account-esc/) |
| Post-quantum TLS key exchange. A security-posture item with a long shelf life and a natural pairing with the other PQC rollouts | Amazon Aurora | open | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aurora-postgresql-post-quantum-tls-key-exchange/) |
| SOCI-indexed images "to start training jobs in seconds" — a real cold-start reduction for large training containers | Amazon SageMaker AI | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/sagemaker-ai-soci-images-training/) |
| ACME support for public certificates in GovCloud (US). Follows arch #95; ACME is the mechanism that makes renewal unattended | AWS Certificate Manager | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/acm-acme-support-govcloud-us/) |
| Enhanced mode adds FSx for Windows File Server, FSx for NetApp ONTAP and Red Hat OpenShift Virtualization | AWS DataSync | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/datasync-enhanced-fsx-openshift/) |
| Connector plugins and worker configurations can now be updated in place, which removes a delete-and-recreate cycle | Amazon MSK Connect | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-msk-connect-update-plugin-worker-configurations) |
| Storage autoscaling extended to additional storage volumes | Amazon RDS for Oracle and SQL Server | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-rds-oracle-sqlserver-autoscaling-additional-storage-volumes) |
| Partners can list once and sell through multiple subsidiary accounts | AWS Marketplace | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-marketplace-subsidiary-account-authorization) |
| In-place upgrade to Grafana 13.2 | Amazon Managed Grafana | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/managed-grafana-upgrade-version-13-2/) |
| Now available in additional Regions | Amazon DynamoDB Accelerator (DAX) | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/dax-additional-regions/) |

Eleven announcements. Step Functions as agent tools was the clear pick: it changes
who may start an existing workflow, which is an architecture question rather than a
feature addition, and it reaches every workflow already deployed.

---

## 23 October 2026 — covered by post #61

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Web Search gains domain filtering and user location. Up to 100 `allowed_domains` or 100 `blocked_domains` on the `filters` parameter. The finding is a scoping one: these shape "the results that ground a model's response", while whether the external web is reached at all is governed by `external_web_access` plus the `bedrock-websearch:ExternalWebAccess` IAM permission — "External retrieval takes effect only when you both grant the permission and leave the parameter enabled". AWS names the exfiltration risk and names the parameter, not a domain list, as the remedy | Amazon Bedrock | **#61** | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/bedrock-web-search-domain-user-location/) |
| 1:1 NAT on Transit Gateway and Cloud WAN attachments, "through integration with Regional Private NAT Gateway". The strongest networking item of the week and the best remaining candidate for a deep-dive — it removes an overlapping-CIDR workaround rather than adding a capability | AWS Transit Gateway, Cloud WAN | open | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-transit-gateway-cloud-wan-1-1-nat/) |
| Persistent chat across linked Regions | Amazon Connect Global Resiliency | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-connect-global-resiliency-persistent-chat) |
| EMR charge on EKS reduced by 30 percent — the week's only price cut, and worth a note because it can move an EMR-on-EKS versus EMR-on-EC2 comparison | Amazon EMR on EKS | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/emr-eks-reduces-emr-charge-30-percent/) |
| October 2026 quarterly updates | Amazon Corretto | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-corretto-october-2026-quarterly-updates) |
| Now available in Mexico (Central) | Amazon MWAA | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-mwaa-mexico-central/) |

**Covered in weekly #12.** The 19–23 October window is now closed and written up
as AWS Weekly Intelligence #12, with all 54 What's New announcements inventoried
and every link verified 200. Dailies #57–#61 covered one announcement from each
of the five working days, so no item needed reconciling across the window edge.

---

## For the Validation window — two tooling items found on 24 October

Both surfaced while publishing arch #92, daily #61 and weekly #12 together.
Raised here rather than patched, per the rule about not editing shared checks
from a cloud window.

**1. `publish.py` passes filenames to checks that match on slug, producing a
false green.** `publish.py <post>` scopes the per-post checks by passing the
argument through verbatim. `validate_arch_post.py` and `verify_claims.py` match
on **slug**, not filename, so `publish.py arch-092-security-incident-response`
makes `validate_arch_post.py` match zero posts and report `pass`. In this run it
reported `validate_arch_post.py pass` while the post actually carried one error
(a missing "On this page" block on the weekly) and one warning. Running the same
check by slug found both. This is the most consequential of the two: the scoped
path is the normal path, and it currently reports success for checks that
examined nothing.

**2. `check_lab_post_shape.py` cannot pass under any non-lab scoping.** Commit
`5ff264c` ("Check the AWS lab too, and stop passing when nothing was checked")
correctly made the check fail when its filter matches no post. But `publish.py`
passes the scoped post names to every per-post check, so scoping to any set that
contains no Weekly Lab post now always fails this one — it prints
`NOTHING MATCHED [...] -- this is a failure, not a pass`. Unscoped it passes
cleanly (10 GCP + 24 AWS Weekly Lab posts, all ok). So a correct rule inside the
check is interacting with the scoping in `publish.py` to block every
architecture, daily and weekly publish that uses the scoped path. The rule is
right; the plumbing needs to either skip a per-post check whose series does not
match, or distinguish "nothing matched because this run is not about labs" from
"nothing matched because the filter is broken".

---

## 22 October 2026 — covered by post #60

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Serverless model customization for Muse Glimmer, Qwen3.8 27B and Ministral 3 3B / 8B / 14B, with SFT, DPO and RFT, and a choice of LoRA or full fine-tuning. The finding is in the documented sequence-length table, where "each populated cell shows the maximum sequence length that you can set for that customization technique and training type" — an asterisk means "fixed at 4K and is not overridable", an em dash means the combination is unsupported, and the direction of the LoRA-versus-full-fine-tuning difference reverses between rows (Muse Glimmer 30B SFT is 32K LoRA / 16K FFT; Nemotron 3 Nano 30B DPO is 8K LoRA / 16K FFT) | Amazon SageMaker AI | **#60** | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-sagemaker-muse-qwen-ministral/) |
| Neuron 2.33: TorchNeuron and Neuron Observer, both public beta. Still held on the `doc_hosts` allowlist gap recorded in the 21 October section below. The written post and diagram remain in the scratch area, quotes verified 42 of 42, and it publishes with the next free number once `awsdocs-neuron.readthedocs-hosted.com` is added | AWS Neuron | open | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-announce-neuron-2-33-0/) |
| AWS Continuum for code vulnerabilities now generally available. Carries a News Blog post as well as the What's New entry, which usually means enough documented substance for a deep-dive | AWS Continuum | open | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-continuum-for-code-vulnerabilities-is-now-generally-available) |
| Training session APIs for serverless model customization — "write your own training loop without managing GPUs". Adjacent to #60 and deliberately not folded into it; it is a separate announcement with its own API surface and deserves its own post rather than a paragraph | Amazon SageMaker AI | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/training-session-apis-on-sagemaker-ai) |
| Stack update rollback operations simplified | AWS CloudFormation | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-cloudformation-cdk/) |
| AWS Interconnect — last mile, preview with Megaport | AWS Interconnect | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-announces-AWS-interconnect-last-mile-megaport-preview/) |
| Bedrock InvokeModel APIs and model fallback | AgentCore Gateway | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/agentcore-gateway-invokemodel-fallback/) |
| 5-second default refresh interval | Amazon OpenSearch Serverless | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-opensearch-serverless-supports-5-second-refresh-interval/) |
| Customer Profiles app customization on the agent workspace | Amazon Connect | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/connect-customer-customize-cp) |
| Lambda MicroVMs in four more Regions; Direct Connect 100G in Bangalore; Amazon Quick in Singapore | various | skipped | Low | — |

**Four CVE bulletins the same day**, none of them a daily topic but all worth
noting for anyone running the affected components: Strands Agents SDK A2A
Server (CVE-2026-115419), SAM CLI Terraform Hook (CVE-2026-115414), Athena
engine version 3 (CVE-2026-115416), and `aws-c-mqtt` (CVE-2026-115417).

---

## 21 October 2026 — covered by post #59

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Route 53 Resolved IP Validation. Extends domain filtering past HTTP/HTTPS by checking "the provenance of the destination IP address" rather than a client-asserted SNI or Host header. The finding is the scope: "Every VPC that is associated with it contributes its resolutions to a single shared pool", and that "includes VPCs that are associated with the rule group but don't send traffic through this firewall" — AWS's own warning is that "Sharing a rule group across unrelated deployments therefore widens what each firewall accepts" | AWS Network Firewall | **#59** | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/network-firewall-route-53-ip-validation/) |
| Neuron 2.33: TorchNeuron and Neuron Observer, both public beta. **Written and verified, then held — and the reason is a tooling gap rather than the material.** The substantive facts exist only on `awsdocs-neuron.readthedocs-hosted.com`, which is AWS's own documentation (titled "AWS Neuron Documentation", copyright Amazon.com, linked from the announcement as the official docs) but is not in the `doc_hosts` allowlist in `validate_arch_post.py`, so all 15 docs-sourced claims fail the host check. There is no Neuron documentation on `docs.aws.amazon.com` (404) and the `aws.amazon.com` product page carries none of the specifics — zero occurrences of TorchNeuron, PrivateUse1, DaemonSet, unhealthy or unknown. The held post and diagram are in the scratch area outside the worktree; its quotes are already verified 42 of 42. Publishes with the next free number once the allowlist is extended | AWS Neuron | open | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-announce-neuron-2-33-0/) |
| On-Demand Capacity Reservations support | Amazon Aurora and Amazon RDS | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-aurora-rds-on-demand-capacity-reservations/) |
| Multi-Region replication extended to AWS GovCloud (US) | Amazon Cognito | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/cognito-multi-region-us-govcloud/) |
| Builds new networks and modernizes security groups; separately, storage migration assessments for S3, EBS, EFS and FSx | AWS Transform | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-transform-new-networks/) |
| Custom sequence lengths for serverless model customization jobs | Amazon SageMaker AI | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/sagemaker-custom-sequence-lengths/) |
| Server access log delivery to CloudWatch Logs in five more Regions; Direct Connect 100G in Manchester; two new Connect agent workspace layouts; Beam model on JumpStart | various | skipped | Low | — |

**For the Validation window.** The `aws` series `doc_hosts` tuple in
`validate_arch_post.py` is `('docs.aws.amazon.com', 'aws.amazon.com')`. AWS
publishes the Neuron, NKI and Inferentia documentation on
`awsdocs-neuron.readthedocs-hosted.com` instead, and nothing equivalent exists
on either allowed host. The check is doing its job — the rule is
under-inclusive, and extending it is a one-line change that also unblocks every
future Trainium and Inferentia post. Raised here rather than patched from the
AWS window, per the rule about not editing shared checks from a cloud window.

**A note on today's substitution.** The daily was asked for on the Neuron
announcement. The Neuron post was written and its quotes verified before the
host check surfaced the problem, so the choice was between publishing a badge
that covered less of the post than usual, dropping the badge against the
standing rule that every technical post carries one, or writing a different
daily. Jayanth chose the third. Nothing about the Neuron material is in doubt.

## 16 October 2026 — no daily deep-dive; covered in weekly #11's inventory

Eleven items, four of them AWS End User Messaging registration improvements.
Nothing outranked the strongest held item, so post #56 took ARC Region switch
from 14 October instead. Friday's eleven are all in weekly #11's inventory —
see the note at the top of this file about a missed daily slot not being
missed coverage.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| End-to-end managed OTP verification in Notify. AWS now generates, delivers and verifies the code rather than sending one you generated. **Held deliberately, and the reason matters:** the announcement describes a code configuration holding the code type, length, validity window and attempt count — the parameters that decide whether a managed OTP flow is sound — and as of 17 October those controls appear in neither the End User Messaging user guide nor the SMS Voice v2 API reference, while the documented send path still passes `code` as a template variable. Write it when the documentation lands; an authentication primitive whose expiry and lockout behaviour cannot be read is not yet writable | AWS End User Messaging | open | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-end-user-messaging-adds-end-to-end-managed-OTP) |
| Log centralization now in GovCloud (US) and 13 additional commercial Regions | Amazon CloudWatch | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-cloudwatch-centralization-region-expansion) |
| Azure-to-AWS cloud-native .NET code conversion, GA | AWS Transform | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-transform-azure-to-aws-code-conversion/) |
| Durable functions reach GovCloud (US-West) and (US-East) — fourth Lambda durability item of the week | AWS Lambda | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/durablefunctions-govcloud/) |
| Brand Profiles — store brand and company information once and reuse across registrations | AWS End User Messaging | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-end-user-messaging-now-supports-brand-profiles) |
| Now in scope for FedRAMP Class C in AWS US Regions where Braket is available | Amazon Braket | open | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/braket-fedramp-class-c/) |
| Second-generation Outposts racks supported in Mexico (Central) | AWS Outposts | open | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-outposts-racks-mexico-central/) |
| Registration improvements, and a guided wizard for RCS registration videos | AWS End User Messaging | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-end-user-messaging-adds-registration-improvements-for-faster-higher-quality-submissions) |
| Nemotron 3.5 Super VL and Beam by Reflection on SageMaker JumpStart | Amazon SageMaker | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/01/reflection-beam-on-sagemaker-jumpstart-and-aws-trainium/) |

**Weekly #11 numbers, for the record:** 65 announcements over 12–16 October,
against 36 the week before — close to a doubling. Per day: Monday 11, Tuesday
10, Wednesday 13, Thursday 20, Friday 11. All 19 feeds returned items on the
Saturday audit and no truncation warning fired; the What's New feed held
5 to 16 October, so the window sat inside the 100-item cap.
`build_weekly_inventory.py` validated 65 of 65 links at 200.

**A note on counts.** A Friday-afternoon fetch of the same window returned 63
items; the Saturday fetch returned 65. Two Friday announcements had not yet
appeared when the earlier fetch ran. This is exactly why the roundup is
composed on Saturday from a fresh fetch rather than pre-written on Friday.

**Reconciliation for the week:** #52 took 12 Oct, #53 took 13 Oct, #54 took
14 Oct, #55 took 15 Oct, and #56 took 14 Oct's ARC Region switch as a held
item. So four of five news days got a deep-dive and 16 October did not.

**The week's theme, recorded because it was only visible in aggregate:** four
separate Lambda announcements — Web Functions (12th), durable payload limits
(13th), the Go Durable Execution SDK (15th) and durable functions in GovCloud
(16th) — plus CloudFront accepting Web Functions as an origin. Individually
each is a bullet point. Together they are Lambda becoming a place to run a web
server and a long-lived workflow, and the Web Functions concurrency change
retires the one-request-per-environment assumption that #52 is about.

## 15 October 2026 — covered by post #55

Twenty announcements, the busiest day of the week. The DevOps Agent /
Resilience Hub integration took the slot on the strength of one sentence in the
documentation rather than anything in the announcement.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| DevOps Agent investigations attached to failure mode findings and resilience test runs. The finding is the standing of the output: "The DevOps Agent verdict is advisory; your test run's own result remains authoritative" — correct separation — sitting beside "test report generation completes when DevOps Agent completes the investigation", so the advisory component gates the authoritative artefact. The identity design is exemplary and worth copying: no new role, no trust policy change, eight named actions, and AWS naming two managed policies and telling you not to attach them | AWS Resilience Hub | **#55** | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-devops-agent-test-results-aws-resilience-hub/) |
| Timestamp-based stream processing. Lets a consumer start from a point in time rather than from a shard iterator type, which changes how replay and backfill are written | Amazon DynamoDB Streams | open | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-dynamodb-streams-timestamp-processing) |
| Dual-stack support for VPC origins | Amazon CloudFront | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/cloudfront-vpc-origin-dualstack/) |
| Durable Execution SDK for Go now GA — the third Lambda durability item this month | AWS Lambda | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-lambda-durable-go-sdk-support/) |
| Microsecond-accurate time on 135 additional EC2 instance types, all commercial Regions | Amazon Time Sync Service | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/time-sync-additional-instances-all-regions) |
| Cyber Risk Institute profile version 2.2 | AWS Security Hub CSPM | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/security-hub-cspm-cri-profile-v22/) |
| Shared VPC support | AWS HealthOmics | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/omics-workflows-shared-vpcs/) |
| Aggregate and default routes for ODB peering | Oracle Database@AWS | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/oracle-database-aws-aggregate-routes-odb/) |
| PostgreSQL 19 RC1 in the Database Preview Environment | Amazon RDS | open | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/postgresql-19-rc1-amazon-rds-database-preview-environment/) |
| The rest were Region expansions and model availability: Bedrock AgentCore web search to GovCloud and three Regions, SageMaker Studio sign-in options, EC2 T8i in São Paulo, AWS Transform in Singapore and seven more Aurora cross-Region targets, MSK Connect and Glue Schema Registry in the European Sovereign Cloud, Redshift long-term system table retention, S3 Metadata in six more Regions, Prometheus Collector in New Zealand, MWAA AI agent skills, Muse Spark Open on JumpStart | various | skipped | Low | — |

## 14 October 2026 — covered by post #54

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Resource criticality for exposure prioritization. The finding is the default path: criticality is "inferred... from resource tags and resource names, with no configuration required", "always on for all customers", "no new enablement" — so naming conventions chosen for human convenience became an input to how findings rank, overnight. The risk is asymmetric, because old systems with dull names are disproportionately likely to carry real risk | AWS Security Hub | **#54** | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/security-hub-resource-criticality/) |
| ARC Region switch adds four new capabilities, including target health and SSM and Lambda integration. Taken by #56 on 17 October as a held item, after a thin Friday. The finding was the inverted default: the quota parity check is enabled for new plans and disabled for every plan that predates it | Application Recovery Controller | **#56** | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/region-switch-target-health-ssm-lambda/) |
| Log routing and chained log parsers. Underrated: parsing chained at ingest changes what a log group costs and what a query can assume | Amazon CloudWatch | open | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/cloudwatch-pipelines-log-routing/) |
| Secrets Manager storage for SFTP server host keys — removes a long-standing place where a private key sat in service configuration | AWS Transfer Family | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/transfer-family-secrets-host-keys/) |
| Recursive loop detection extended to EventBridge custom event buses | AWS Lambda | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/lambda-recursive-loops-eventbridge-custom) |
| License type conversions for Ubuntu Pro purchased through AWS Marketplace | AWS License Manager | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-license-manager-conversions-ubuntu-pro-marketplace/) |
| RDS Proxy now supports SQL Server 2022 | Amazon RDS | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/rds-proxy-supports-sqlserver-2022) |
| Blockchain Snapshots for node bootstrapping | AWS | open | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/blockchain-snapshots-node-bootstrapping/) |
| HealthOmics container registry expansion and Nextflow resource fallback order; Backup for FSx in New Zealand; Transfer Family console SVG and ICO logos; S3 on the Vercel Marketplace | various | skipped | Low | — |

## 13 October 2026 — covered by post #53

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| The AWS AI/ML skill in the Agent Toolkit for AWS | Amazon SageMaker AI | **#53** | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/bring-sagemaker-ai-expertise-to-your-coding-agent/) |
| LiveTaskCount added and the charge for RunningTaskCount removed. A metric going free is rarer than a metric appearing, and anybody who designed around the cost of RunningTaskCount should revisit that decision | Amazon ECS | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/ecs-service-metrics/) |
| Enhanced mode adds FSx for OpenZFS, NFS 4.2 and object metadata controls | AWS DataSync | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/datasync-enhanced-openzfs-nfs42-metadata/) |
| Durable operation and checkpoint payload limits increased | AWS Lambda | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-lambda-durable-gen-limit-increase/) |
| Custom metadata for registry records | AWS Agent Registry | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-agent-registry-custom-metadata-registry-records) |
| Registrations, transfers and renewals for Premium Domains | Amazon Route 53 | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/route-53-premium-domains/) |
| DCV 2026.0 with RHEL 10 support; Deadline Cloud accessible-resource discovery; Location Service API Playground; RDS SQL Server cumulative update | various | skipped | Low | — |

## 12 October 2026 — covered by post #52

Monday. Lambda Web Functions was the clear item, and the only one of the eleven
that changes an invariant rather than a limit.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Lambda Web Functions. The finding is that concurrent requests now share one execution environment, which breaks the one-request-per-environment invariant that every piece of Lambda advice about module-level state was written against. AWS's own wording — "For each concurrent request, Lambda provisions a separate instance of your execution environment" — no longer describes this function type | AWS Lambda | **#52** | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-lambda-web-functions/) |
| Lambda Web Functions as a CloudFront origin — the companion announcement, and the reason the feature matters at the edge | Amazon CloudFront | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/cloudfront-lambda-web-functions-origin/) |
| Consumption-based pricing for short-term memory | Amazon Bedrock AgentCore | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/agentcore-memory-consumption-based-pricing) |
| Custom ports for public SFTP servers | AWS Transfer Family | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/transfer-family-custom-ports-public-sftp) |
| EC2 G7 instances in Europe (Frankfurt) and Europe (Stockholm) | Amazon EC2 | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-g7-european-regions/) |
| Connect step-by-step guide prefill for after contact work, plus the remaining Region and model items | various | skipped | Low | — |

**Held items carried into this week, oldest first.** The 5 October IAM Identity
Center pair has now aged past the feed horizon without being written, which is
the failure this file exists to make visible rather than to prevent:

- **IAM Identity Center network access controls for Identity Store** (5 Oct) —
  flagged as the strongest unwritten item for five consecutive days and never
  taken. Past the horizon; the link in the 10 October section is the record.
- **Client VPN device posture assessment** (5 Oct) — same, and paired with it.
- **GuardDuty RDS Protection data exfiltration and destruction detection**
  (9 Oct) — still the strongest unwritten *security* item, and still open. It
  interacts with the suppression-rule behaviour in #74 and with the resource
  criticality ranking introduced in #54.
- **ARC Region switch, four new capabilities** (14 Oct) — new to this list and
  the strongest held item overall, now that #55 has made Region switch part of
  what an investigation observes.
- **CloudWatch log routing and chained log parsers** (14 Oct).
- **DynamoDB Streams timestamp-based processing** (15 Oct).
- **Transfer Family host keys in Secrets Manager** (14 Oct).
- **ECS RunningTaskCount becoming free** (13 Oct).
- **AWS Capabilities by Region availability notifications** (7 Oct) — still
  underrated, still unwritten.
- **Redshift Apache Iceberg materialized views** (5 Oct) — past the horizon.

## 10 October 2026 — covered by post #51, plus weekly #10

Saturday: three posts. Architecture #78 (Cognito tokens), daily #51, and the
5-9 October roundup.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Findings export to S3 in CSV or JSON (OCSF), on demand, from any findings page. The finding is provenance: "An export captures the findings that match the filters on the page you start it from", the default CSV is **nine columns**, and none of them records which filters produced the file — for an artefact AWS positions as "a point in time record for audits". JSON (OCSF) "always contain the complete finding", so format is a completeness decision rather than a convenience one | AWS Security Hub | **#51** | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/security-hub-exports-s3-csv-json/) |
| RDS Protection now detects data exfiltration and destruction in Aurora and RDS. **The week's most important security item and still unwritten.** A new detection class inside a plan many accounts enabled years ago, so nothing visibly changes until it fires — and it needs checking against suppression rules written before these finding types existed (see #74) | Amazon GuardDuty | open | **High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/guardduty-rds-data-exfiltration/) |

**Weekly #10 numbers, for the record:** 36 announcements over 5-9 October,
against 79 the week before. All 19 feeds healthy on the Saturday audit, no
truncation warning — the What's New feed held 29 September to 9 October, so the
window sat comfortably inside the 100-item cap. `build_weekly_inventory.py`
validated 36 of 36 links at 200.

**A clean reconciliation this week, the first of its kind:** every one of the
five news days produced a daily deep-dive — #47 (5 Oct), #48 (6 Oct), #49
(7 Oct), #50 (8 Oct), #51 (9 Oct). No orphaned posts and no uncovered days.

**One quiet theme the roundup names:** sovereignty. EC2 R8gd and R8g both landed
in the AWS European Sovereign Cloud (Germany) Region, S3 Vectors pre-filtering
reached GovCloud, Claude models reached GovCloud twice, and the Architecture
blog published a Digital Sovereignty Lens for the Well-Architected Framework.
None is a headline alone.

**Held items, oldest first. The 1 October pair is now past the feed horizon and
should be treated as reference only:**

- **IAM Identity Center network access controls for Identity Store** (5 Oct) —
  five days old and *still* the strongest unwritten item. Flagged in the roundup
  under "What I would act on". Next daily slot should probably take it.
- **Client VPN device posture assessment** (5 Oct) — pairs naturally with the
  item above; both answer "the credential was valid and the device should not
  have been there".
- **AWS Continuum for Penetration Testing in CI/CD** (5 Oct, new to this list) —
  the unanswered question is what a failing result does to a deployment.
- **Redshift Apache Iceberg materialized views** (5 Oct) — strongest held
  non-security item, displacing DynamoDB filtered export.
- **AWS Capabilities by Region availability notifications** (7 Oct) —
  underrated; turns Regional feature checking from a chore into a subscription.
- **Control Tower AFT plan-only customization runs** (5 Oct).
- **Batch job metrics to CloudWatch** (6 Oct) and **Batch EKS access entry
  authentication** (5 Oct).
- **GuardDuty Runtime Monitoring in the Security Hub Threat Analytics plan**
  (2 Oct) — now interacts with #45, #74, #75, #77 and the new RDS Protection
  detections.
- **Security Hub remediation plans** and **Secrets Manager posture
  recommendations** (1 Oct) — past the feed horizon. Links here are the record.

## 9 October 2026 — covered by post #50

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Cost Explorer, Budgets and Dashboards gain an Amazon Bedrock **product attributes** dimension — model, model provider, inference type, feature. The finding is the verb asymmetry in one sentence: "In Cost Explorer and Dashboards, you can **group and filter** costs by these attributes. In Budgets, you can **filter** budgets by the same attributes." Grouping covers values that appear later; filtering does not. So per-model alerting is one budget per model, and a model a team adopts next week sits outside every per-model budget while the budgets keep passing | AWS Cost Management / Amazon Bedrock | **#50** | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-bedrock-attributes-in-cost-explorer/) |

Suggested by Jayanth. The attribute worth more than the headline is **inference
type** — "input tokens or output tokens" — because it is the only one of the
four that points at a change rather than at a culprit: input spend is context
and prompt size, output spend is generation length, and the two have opposite
remedies.

**One thing deliberately left unclaimed:** the announcement does not say
whether the dimension applies to spend from before the launch. Cost allocation
tags are not retroactive and AWS-supplied dimensions generally behave
differently, but the page is silent, so the post says to check the console
rather than asserting either way. Same discipline as #48's open question on how
the CA performs the ACME challenge check.

Also recorded: the dimension is free, and excluded from "the AWS GovCloud (US)
Regions and the China (Beijing) and China (Ningxia) Regions".

**Held items, oldest first. The top two are now four days old and the 1 October
pair should be treated as past the feed horizon:**

- **IAM Identity Center network access controls for Identity Store** (5 Oct) —
  still the strongest held item, and the one most likely to be regretted.
- **Client VPN device posture assessment** (5 Oct).
- **Security Hub remediation plans** and **Secrets Manager posture
  recommendations** (1 Oct) — past a week. The links in this file are now the
  only record; assume the What's New feed has dropped them.
- **GuardDuty Runtime Monitoring in the Security Hub Threat Analytics plan**
  (2 Oct) — interacts with #45, #74, #75 and now #77, since Inspector findings
  reach Security Hub too.
- **DynamoDB filtered export to S3** (1 Oct) — strongest held non-security item.
- **Batch job metrics to CloudWatch** (6 Oct).

## 8 October 2026 — covered by post #49

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| 77 additional resource types supported for recording. The finding is not the count but the sentence "if you have enabled recording for all resource types, then AWS Config will automatically track these new additions" — coverage and cost both move with no action on the account's side, while a selected-list account gains nothing until somebody edits the list. Several of the new types are controls rather than workloads (`GuardDuty::TrustedEntitySet`, `InspectorV2::CodeSecurityScanConfiguration`, `Braket::SpendingLimit`), and for a control the modification is the security event | AWS Config | **#49** | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-config-new-resource-types/) |

Suggested by Jayanth, and it earned the slot on the automatic-tracking sentence
rather than on the count.

**Two source problems worth recording, both found by the checks rather than by
re-reading:**

1. The announcement says *"also available in **Config** rules and **Config**
   aggregators"*. The draft had quoted it as "AWS Config rules and AWS Config
   aggregators" — two words inserted inside quotation marks. Caught by the
   verbatim quote checker, not by any shared script.
2. **The AWS Config pricing page's rate tables carry no figures in the served
   HTML.** Every rate is a client-side placeholder — `{priceOf!config/config!
   Config!Rules!first!100000}` and seven others. The only hard numbers in the
   fetched body are inside the *worked pricing examples*: `$0.003 per continuous
   configuration item` and `$0.012 per periodic configuration item`. So the
   continuous/periodic rates are quotable with their provenance flagged (the
   same treatment #48 gave the per-ENI PrivateLink rate), and the **rule
   evaluation rate is not sourceable from that page at all**. It was dropped
   from the post; the tier structure, which *is* in the body, stayed.

   This is the `docs.aws.amazon.com` shell problem in a new shape: the page
   returns 200 with real prose and no prices. `verify_claims.py` reported "all
   figures found" for the draft because the figures it checked were the ones
   present. Flagged for the Validation window.

The derive that survived: `0.012 / 0.003` = **4 changes per day**, the line
above which continuous recording is cheaper than periodic. Most of the 77 new
types sit well below it, which makes recording frequency a per-type decision.

## 7 October 2026 — covered by post #48 (published 7 Oct, covering 6 Oct news)

No daily post was written against 7 October's news; the slot published on
7 October covered the previous day's ACM announcement. Recorded here so the
ranking is not lost to the feed horizon.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Macie automated sensitive data discovery material was read on this date for architecture post #76 rather than for a daily — not an announcement | Amazon Macie | **arch #76** | n/a | [link](https://docs.aws.amazon.com/macie/latest/user/discovery-asdd-how-it-works.html) |

**Held items, oldest first, and the top two are now three and four days old:**

- **IAM Identity Center network access controls for Identity Store** (5 Oct) —
  still the strongest held item.
- **Client VPN device posture assessment** (5 Oct).
- **Security Hub remediation plans** and **Secrets Manager posture
  recommendations** (1 Oct) — now past a week, so assume the What's New feed no
  longer carries them. The links here are the only record.
- **GuardDuty Runtime Monitoring in the Security Hub Threat Analytics plan**
  (2 Oct) — interacts with #45, #74 and #75.
- **DynamoDB filtered export to S3** (1 Oct) — strongest held non-security item.
- **Batch job metrics to CloudWatch** (6 Oct).

## 6 October 2026 — covered by post #48

A two-item day, the thinnest since this series started. Both are listed; the
ACM item had enough underneath it to carry a post on its own.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| ACME issuance through AWS PrivateLink — a managed ACME endpoint plus a standard VPC interface endpoint, and private DNS resolves the existing directory URL inside the VPC so there are "no changes to your ACME clients". The finding is what that transparency costs: with identical client config on both paths, which route a certificate took is a property of the VPC that resolved the name, not of anything the client records. Also that an endpoint created without private DNS leaves clients on the public path, successfully and silently | AWS Certificate Manager | **#48** | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/AWS-Certificate-Manager-ACME-Privatelink) |
| Batch now publishes job metrics to Amazon CloudWatch | AWS Batch | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-batch-job-cloudwatch-metrics/) |

Note the scope: this is ACM **public** certificate issuance, not AWS Private CA.
#71 and #47 earlier this week were both Private CA, and conflating the two would
be easy — different trust store, different billing.

**Held items are now the stronger half of this file.** Still open and worth
slots, oldest first:

- **IAM Identity Center network access controls for Identity Store** (5 Oct) —
  the strongest held item, and now two days old.
- **Client VPN device posture assessment** (5 Oct).
- **Security Hub remediation plans** and **Secrets Manager posture
  recommendations** (1 Oct) — both a week old, so both approaching the point
  where the What's New feed no longer carries them. Their links are recorded
  here, so they are not lost, but they will stop being "news".
- **GuardDuty Runtime Monitoring in the Security Hub Threat Analytics plan**
  (2 Oct) — interacts with #45 and #75, and still deliberately unrushed because
  the cost question depends on which plan you are already on.
- **DynamoDB filtered export to S3** (1 Oct) — strongest held non-security item.

On a two-item day the case for taking a held item instead was real. ACM won
because the announcement had a mechanism worth examining rather than a
capability to summarise, and because the private-DNS behaviour produces a
failure mode that looks like success.

## 5 October 2026 — covered by post #47

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Detailed certificate issuance logs — a new `IssueCertificateDetails` CloudTrail service event carrying the complete to-be-signed certificate, the issuing CA, the requester and the signing status. The finding is what the old event omitted: it "did not capture the certificate content, information about the CA that signed it, or issuances that failed before signing", so a rejected `IssueCertificate` call left no trace. Note the narrowing — pre-signing failures specifically, with name constraints as the named example — and that cross-account, the event goes to the CA owner account | AWS Private CA | **#47** | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-private-ca-certificate-issuance-logs/) |
| IAM Identity Center supports network access controls for Identity Store | IAM Identity Center | open | **Med-High** | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-identity-store-network-controls/) |
| Client VPN supports device posture assessment | Client VPN | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-client-vpn-device-posture/) |
| Continuum for Penetration Testing supports continuous testing integrated into a CI/CD pipeline | AWS Continuum | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-continuum-penetration-testing/) |
| Batch supports Amazon EKS access entry authentication | AWS Batch | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-batch-access-entries/) |
| Control Tower AFT supports plan-only customization runs | Control Tower | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/aws-control-tower-aft/) |
| Redshift supports creating and refreshing Apache Iceberg materialized views | Redshift | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/redshift-iceberg-materialized-views) |
| EC2 introduces shared tags for Amazon Machine Images | EC2 | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/ec2-ami-shared-tags) |
| Nova 2.5 Sonic with improved reasoning for voice agents | Amazon Nova | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-nova-2.5-sonic/) |
| GLM 5.3 by Z.ai generally available on Bedrock | Bedrock | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-bedrock-glm-5-3/) |
| AWS Advanced Ruby Driver Wrapper generally available | AWS SDKs | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-ruby-driver-wrapper-available/) |

Private CA won on adjacency as much as importance: Architecture #71 published
three days earlier is about Private CA, and #71's audit advice was the per-CA
audit report, which answers a retirement question rather than a per-issuance
one. This fills that gap and adds the thing nothing had — a record of rejected
issuances.

Two held security items are stronger on raw importance and are worth slots:
**IAM Identity Center network access controls for Identity Store** is the
strongest held item in the file right now, and Client VPN device posture
assessment is close behind. Both are access-control capabilities rather than
observability ones.

A process note worth recording, because it cost real time today. The What's New
page for the Private CA item was fetched via a summarising fetch, and the
summary's phrasing was not the page's wording. Ten of nineteen quoted passages
in the draft failed the verbatim check, four of them because they were the
summariser's sentences rather than AWS's — including the one the post's thesis
rested on. Scraping the page body directly also surfaced two facts the summary
had dropped entirely: the cross-account delivery rule, and algorithm migration
tracking as a stated use case. For announcement pages, scrape the body and
quote from that.

## 2 October 2026 — covered by post #46

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| VPC Lattice support for blue/green, linear and canary deployments — target group, listener and rule are each "an Elastic Load Balancing or VPC Lattice resource", so the managed strategies now work without adding a load balancer. The finding is in the limits: `stepPercent` goes down to 3.0 and `stepBakeTimeInMinutes` up to 1440, which multiply to 33 days against a documented 30-day overall deployment timeout, and CloudFormation caps the whole deployment at 36 hours | ECS | **#46** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-ecs-vpc-lattice-blue-green-deployments) |
| GuardDuty Runtime Monitoring is now included in the Security Hub Threat Analytics plan | GuardDuty, Security Hub | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-security-hub-runtime-monitoring/) |
| AgentCore Gateway supports private TLS certificates for VPC endpoints | Bedrock AgentCore | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/agentcore-gateway-private-tls-vpc/) |
| AWS Health introduces the version catalog for software lifecycle management | AWS Health | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-health-introduces-version-catalog-software-lifecycle-management) |
| Aurora DSQL now supports partial indexes | Aurora DSQL | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aurora-dsql-partial-indexes/) |
| EKS and EKS Distro support Kubernetes version 1.37 | EKS | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-eks-distro-kubernetes-version-1-37) |
| ElastiCache for Valkey supports OpenTelemetry metrics and detailed monitoring | ElastiCache | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-elasticache-valkey-opentelemetry-metrics-detailed-monitoring) |
| The AWS MCP Server is available in six additional Regions | AWS MCP Server | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-mcp-server-six-additional-regions/) |
| AWS Brazil automates distribution of non-Brazilian software product licenses to Brazilian customers | AWS Marketplace | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-brazil-software-license-distribution/) |

A nine-item day, and ECS won on depth. The announcement is a capability line;
the linear deployment page underneath it documents two dials and three timeouts
whose product does not fit, which is the same shape as the week's other
findings. It also follows #37 cleanly — that post covered the deployment
timeline and circuit-breaker rollback, and this one covers the traffic-shifting
strategies the circuit breaker explicitly does not serve.

AgentCore Gateway private TLS certificates is the strongest held item by
adjacency: Architecture #71 published the same morning is about AWS Private CA,
and a gateway that accepts private certificates for VPC endpoints is a direct
consumer of one. Worth writing while #71 is recent.

GuardDuty Runtime Monitoring moving into the Security Hub Threat Analytics plan
is a packaging change with a cost question attached, and it interacts with #45:
`runtime_monitoring` is one of the eight keys a GuardDuty declarative policy
governs, so enablement and billing now arrive from two different directions.

## 1 October 2026 — covered by post #45

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Centralized management using AWS Organizations declarative policies — one `GUARDDUTY_POLICY` governing the foundational detector plus all seven protection plans, all commercial Regions and GovCloud (US). The finding is in the syntax: a Region block "fully replaces the default for that Region", so an override written to disable one feature drops every feature it did not re-list, and detaching departs from the general declarative-policy rollback rule | GuardDuty | **#45** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/guardduty-org-enablement-policies/) |
| Security Hub introduces remediation plans to prioritize and fix security exposures | Security Hub | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-security-hub-remediation-plans/) |
| Actionable secrets security posture recommendations in the Secrets Manager console | Secrets Manager | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-secrets-manager-security-posture-recommendations) |
| IAM Identity Center extends multi-Region support to more Regions | IAM Identity Center | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-iam-identity-center-extends-multi-region-support-to-more-aws-regions) |
| Filtered export from DynamoDB to S3 — export a subset rather than the whole table | DynamoDB | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-dynamodb-introduces-filtered-export/) |
| Cross-Region queries for your data lake | Redshift | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/redshift-cross-Region-queries-for-data-lake) |
| DNS analytics and insights for Route 53 Global Resolver and DNS Firewall | Route 53 | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/route-53-dns-analytics-insights/) |
| Glue Data Catalog supports table optimization, statistics and crawlers for Apache Iceberg V3 | Glue | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-glue-iceberg-v3-optimization/) |
| Well-Architected Agent in **preview** — AI-powered review of a cloud environment | Well-Architected Tool | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-well-architected-agent/) |
| Serverless Storage on EMR Serverless supports terabyte-scale shuffle | EMR Serverless | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/emr-serverless-terabyte-scale-shuffle/) |
| S3 Tables support up to 100 table buckets per Region per account | S3 Tables | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-s3-tables-table-bucket-increase) |
| Transfer Family supports custom CloudWatch log groups for managed workflows | Transfer Family | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/transfer-family-custom-cloudwatch-log-groups/) |
| Budgets supports email verification for notification subscribers | Budgets | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/aws-budgets/) |
| S3 Object Lock variable retention with event holds reaches GovCloud (US) | S3 | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/10/s3-object-lock-variable-retention-event-holds-aws-govcloud/) |
| DAX available in additional Regions | DynamoDB | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-dynamodb-accelerator/) |
| Corretto 8 September 2026 patch updates | Corretto | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-corretto-8-sept-2026-updates/) |

GuardDuty won on depth rather than on headline: the announcement is a one-line
capability, and the syntax page underneath it carries a replacement-not-merge
rule that costs coverage silently. It also pairs with Architecture #70, published
the same day — declarative policies enforce configuration where SCPs and RCPs
deny permissions, and both fail on what was left out rather than on what was
written.

A strong security cluster is held: Security Hub remediation plans, Secrets
Manager posture recommendations and IAM Identity Center multi-Region all landed
the same day and all three are worth a slot. DynamoDB filtered export is the
strongest non-security held item.

Three security bulletins the same day, noted here because they are the kind that
age out unread: CVE-2026-104002, fail-open error handling in the data masking
utility in Powertools for AWS Lambda (Python) — a masking utility that fails open
is the exact shape this series keeps finding; CVE-2026-97662, argument injection
in the `security-agent-mcp-server` diff scan; and CVE-2026-104020, uncontrolled
recursion in the Ion reader in Amazon Ion Python.

## 30 September 2026 — covered by post #44

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Metadata pre-filtering — filters now evaluated before the similarity search, up to 5x more matching vectors on selective filters, new $startsWith operator. The finding is the cutover: buckets created before 30 September 2026 are CLASSIC, where the docs now admit "queries with filters may return fewer than top K results" | S3 Vectors | **#44** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/s3-vectors-introduces-metadata-pre-filtering/) |
| Aurora Serverless scales faster with instant 16-ACU scaling for agentic AI and bursty workloads | Aurora | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aurora-serverless-instant-16-acu-scaling/) |
| GPT-6 Astra supports UltraFast mode on Bedrock | Bedrock | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/openai-gpt-6-astra-ultrafast-on-amazon-bedrock/) |
| Aurora and RDS support AMD-based R8a instances | Aurora, RDS | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/aurora-rds-amd-r8a/) |
| CLI supports bulk skill updates and version checks for the Agent Toolkit | AWS CLI | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/aws-cli-agent-toolkit-update-skill/) |
| Grafana 13.2 workspaces | Managed Grafana | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-managed-grafana-now-supports-creating-grafana-13-2-workspaces) |
| Scaling logs | Parallel Computing Service | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/aws-pcs-scaling-logs/) |
| WorkSpaces Core Managed Instances add NVIDIA Blackwell GPU support | WorkSpaces | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-workspaces-cmi-g7/) |

The S3 Vectors item won on relevance as well as importance: it closes a gap Architecture #61 described in
the abstract — a wrong answer from missing context is indistinguishable from a weak model — and names a
concrete mechanism that was producing it. Aurora Serverless instant 16-ACU scaling is the strongest held
item and is worth writing while agentic workloads are the stated motivation.

## 29 September 2026 — covered by post #43

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Bedrock Managed Agents in **Preview** — built on a customized version of OpenAI's Agents API; 3 US Regions; free during preview. The finding is next to it: Bedrock Agents is now Bedrock Agents Classic and closed to new customers, while AgentCore Harness is already a managed agent loop that already reaches OpenAI | Bedrock | **#43** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/bedrock-managed-agents-preview/) |
| Systems Manager documents can now be shared through AWS RAM | Systems Manager | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/aws-systems-manager-ram-sharing/) |
| Full snapshot size now in the Console and API | RDS | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-rds-full-snapshot-size-available/) |
| GPT-6.1 Sol generally available on Bedrock | Bedrock | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/openai-gpt-6-1-sol-on-amazon-bedrock/) |
| Claude model availability expands to India, South Korea and Singapore | Bedrock | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/claude-region-expansion-in-sk/) |
| Apache Kafka migration assessments for Amazon MSK | AWS Transform | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-msk-migration-assessment-with-aws-transform) |
| PostgreSQL 18.6, 17.11, 16.15, 15.19 and 14.24 | Aurora | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-aurora-postgresql-18-6-17-11-16-15-15-19-14-24/) |
| Extended Support minor versions 13.23, 12.22 and 11.22 | RDS for PostgreSQL | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-rds-postgresql-extended-support/) |
| Business users can manage more reference data in real time | Amazon Connect | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-connect-manage-data-tables/) |
| Unified graphics images | WorkSpaces Applications | open | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-workspaces-applications-unified-graphics-images/) |
| AWS Service Availability Updates | various | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/aws-service-availability/) |

This is the first Preview item to win a daily slot, and it was chosen deliberately against the bias this
file warns about — re-ranking from scratch each day favours GA, all-Regions, well-documented launches, so
Previews never win on the day. The BMA documentation page is still a shell, so the post is sourced from
the announcement plus the AgentCore and Bedrock Agents pages, which is where the real finding turned out
to be.

## 28 September 2026 — covered by post #42

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Logically air-gapped vault support for FSx for NetApp ONTAP — the backups sit in an AWS Backup service owned account, which CloudTrail reports as shared outside your organization; always compliance-mode locked, 7-day minimum retention, KMS key immutable after creation, RAM sharing to individual account IDs only | AWS Backup | **#42** | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/aws-backup-air-gapped-vault-fsx-ontap/) |
| Face Liveness now returns Feedback Codes | Rekognition | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/rekognition-liveness-feedback-codes/) |
| Retryable writes support | DocumentDB | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-documentdb-retryable-writes/) |
| 5 MongoDB aggregation stages and change stream capabilities in 8.0.2 | DocumentDB | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-documentdb-8-0-2/) |
| Future-dated Capacity Reservations now support postponing start dates | EC2 | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/ec2-fcr-postpone-start-date/) |
| Grok 4.7 available on Bedrock | Bedrock | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-bedrock-grok-4-7/) |
| Claude Sonnet 5.5 available on AWS, and separately on GovCloud (US) | Bedrock | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/claude-sonnet-5-5-aws/) |
| September 2026 patch updates | Amazon Corretto | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-corretto-sept-2026-updates/) |

Rekognition Face Liveness was the other strong candidate and was deliberately passed over: Architecture
#67 published the same morning covers Rekognition's quotas, and two Rekognition posts in one day is a
worse use of the slot than a backup-immutability piece. It stays open and is still worth writing.

## 24 September 2026 — covered by post #40

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Enhanced Custom event bus — consumers create their own Subscribers; bus allowance falls 100 to 5 while subscribers rise to 10,000 per bus and throughput to 500,000 events/sec; ordering with content-based dedup; pricing by data transferred, not events; 14 Regions | EventBridge | **#40** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/eventbridge-relaunches-custom-event-buses/) |
| CVE-2026-96883 — type confusion in AWS pgcollection allows remote code execution | pgcollection | **open — high urgency** | High | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-118-aws/) |
| CVE-2026-5747 — out-of-bounds write in Firecracker virtio-pci transport | Firecracker | **open — high urgency** | High | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-015-aws/) |
| CVE-2026-5190 — stack buffer overflow in the AWS C event stream streaming decoder | AWS C libraries | open | Med-High | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-011-aws/) |
| Post-quantum TLS key exchange | RDS for PostgreSQL | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/postgresql-post-quantum-tls-key-exchange/) |
| Network Security Manager GA — us-east-1 only | Network Security Manager | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/network-security-manager-us-east-va/) |
| HyperPod Inference Gateway for scalable LLM inference | SageMaker | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/sagemaker-hyperpod-inference-gateway/) |
| Durable functions reach the European Sovereign Cloud | Lambda | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/durablefunctions-european-sovereign-cloud/) |
| Multi-AZ for SQL Server Developer Edition | RDS | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-rds-sql-server-multi-az-developer-edition/) |
| Spark Connect for interactive workloads on EMR on EKS | EMR | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/emr-eks-spark-connect-interactive/) |
| PostgreSQL 19 Beta 4 in the RDS Database Preview Environment | RDS for PostgreSQL | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/postgresql-19-beta-4-amazon-rds-database-preview-environment/) |
| Extended Support minor versions 5.7.44-rds.20260902 and 8.0.46-rds.20260908 | RDS for MySQL | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-rds-mysql-extended-support-minor-5744-8046-rds/) |
| Global Datastore supports tagging and tag-based access control | ElastiCache | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-elasticache-global-datastore-tagging/) |
| Available in 5 new Regions and 8 Local Zones | GameLift Servers | open | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-gamelift-servers-region-expansion-2026) |
| Issues with the Athena ODBC Driver; issues with Research and Engineering Studio; AWS Ops Wheel CVE-2026-6911 and CVE-2026-6912 | various | open | Low-Med | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-013-aws/) |

Three security bulletins on one day is worth noting, and two of them are remote code execution or
memory corruption in code that runs inside the trust boundary — pgcollection and Firecracker. Neither
became the post because the EventBridge relaunch changes an architecture rather than a version number,
but both are higher urgency than anything else in this table and are held here deliberately.

## 23 September 2026 — covered by post #39

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Service-Managed Partition Keys — the service places records by available warm capacity, so no partition key is supplied; scoped to workloads "where record ordering is not required", because the key was also the per-key ordering guarantee | Kinesis Data Streams | **#39** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/kinesis/service-managed-partition-keys) |
| CloudWatch Omni — AI-first observability capturing every prompt, model call and tool invocation; GA in three Regions | CloudWatch | **#38** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-cloudwatch-omni-ai/) |
| Multi-Region strong consistency in more Regions, plus cross-continent configurations | DynamoDB | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/dynamodb-mrsc-additional-regions/) |
| Salesforce and Zendesk as native data source connectors for Managed Knowledge Base | Bedrock | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-bedrock-managed-knowledge-base-salesforce-zendesk-native-data-source-connectors/) |
| EMR on EKS supports IPv6 EKS clusters | EMR | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-emr-eks-ipv6-support) |
| Routing step data in the analytics data lake | Amazon Connect | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-connect-routing-step-data/) |

Not ranked as candidates — blog posts rather than announcements, kept for reference:
ICYMI August 2026 security roundup; ASD multi-factor authentication campaign; single-pane NOC
dashboard for EKS with CloudWatch; FireTV parallel queries and vertical partitioning in DynamoDB;
diskless Apache Kafka on S3 Files; Spark Connect on EMR on EC2; domain-level VPC networking in
SageMaker Unified Studio; querying unstructured data in SageMaker Catalog; HEMA's MCP and Bedrock
journey; agentic conversational video intelligence; open weight models as a coding agent.

## 10 September 2026 — covered by post #30

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Network health indicator extended to Transit Gateway inter-Region peering — a binary "is it AWS" metric, covering the path up to the peering connection | CloudWatch | **#30** | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/cloudwatch-network-monitoring-tgw-support/) |
| CVE-2026-89049 — SSRF in Session Manager port forwarding in SSM Agent; a denylist bypassed by an equivalent address representation, reaching link-local and yielding the instance role's credentials, usable off-instance. Fixed in 3.3.4851.0 | SSM Agent | **open — high urgency** | High | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-107-aws/) |
| Second-generation single-rack Outposts | Outposts | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/single-rack-aws-outposts/) |
| 1 MB execution logs with configurable delivery destinations | API Gateway | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-api-gateway-1-mb-execution-logs/) |
| IAM condition keys ecs:task-cpu and ecs:task-memory on RunTask and StartTask | ECS | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-ecs-expands-condition-key-support/) |
| FIPS-compliant private connectivity for S3 File Gateway | Storage Gateway | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/storage-gateway-fips-privatelink-s3/) |
| RabbitMQ 4.3 | Amazon MQ | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-mq-rabbitmq-43/) |
| Durable functions integrate with Pydantic AI; recursive loop detection in Europe Sovereign Cloud | Lambda | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/aws-lambda-durable-pydantic-ai/) |
| CVE-2026-85228 — integer overflow in tensor buffer validation in Deep Java Library | DJL | open | Low-Med | — |
| Five AWS Elemental launches (contextual metadata, MediaTailor yield optimization and LL-HLS ad insertion, MediaLive A/B watermarking, Dynamic Multiview); Transform .NET unit tests; OpenSearch Serverless on v0; Redshift RG in Zurich; EVS in more Regions | Elemental, Transform, OpenSearch, Redshift, EVS | skipped | Low | — |

**The SSM Agent CVE is the item to watch.** It was written up and then set aside
when the daily slot went to the CloudWatch item on a reader steer; it is the
strongest open item on this file and it is a patch-now finding rather than a
feature. Session Manager port forwarding is the recommended replacement for a
bastion host, so the permission is widely granted. Worth taking the next slot
unless something larger lands.

**Two held drafts now.** `posts/daily-029-lambda-90-minute-timeout.html` carries
`draft: true` with claims and diagram complete — the Lambda 90-minute timeout,
needing only a renumber. The SSM CVE was researched but not written to disk.

---

## 9 September 2026 — covered by post #29

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Diagnosis adds six categories beyond network connectivity — IAM, agent version, status checks, OS configuration, DHMC and hybrid activation — for instances Systems Manager cannot manage | Systems Manager | **#29** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/systems-manager-diagnoses-ec2-unmanaged/) |
| 90-minute function timeout on Lambda Managed Instances — async and ESM only, a 6x increase, and only on the compute type where duration is not the billing unit | Lambda | **drafted, held** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/aws-lambda-90-minute-function/) |
| Graviton5-powered EC2 instances on Lambda Managed Instances | Lambda | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/aws-lambda-graviton5-ec2/) |
| Volume Clones now copy across accounts | EBS | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/ebs-volume-clones-cross-account-copy/) |
| APIs and console for debugging document-level access control | Bedrock Managed Knowledge Base | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-bedrock-knowledge-base-debugging-document-access-control/) |
| Confluence Data Center as a native data source connector | Bedrock Managed Knowledge Base | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-bedrock-managed-knowledge-base-confluence-data-center-native-data-source-connector/) |
| Record-level confidence scores for ML matching | Entity Resolution | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/entity-resolution-record-confidence/) |
| Private CA EKS add-on and Connector for AD in GovCloud (US); .NET modernization GA via CLI; Connect task and email capacity limits; Connect Customer Profiles segment events | Private CA, Transform, Connect | skipped | Low | — |

**Post #29 was taken on a reader steer** rather than by ranking. The Lambda
90-minute timeout was written first and is held as a draft at
`posts/daily-029-lambda-90-minute-timeout.html` with `draft: true`, complete
with claims and diagram — it is the strongest held item for the next quiet day
and needs only a renumber.

**A feed caveat worth keeping.** `fetch_week.py` reported 34 security bulletins
in range for 9 September, with the feed holding exactly 34 — every item in the
feed carried that date. Four of them were already covered by post #26 as
published on 4 September, so the bulletin feed restamps rather than dates its
items. Treat a bulletin count from this feed as "everything currently in the
feed", not "published that day", and check the bulletin's own page before
calling anything new. Same class of error as the roundup-date caveat under
7 September.

---

## 8 September 2026 — covered by post #28

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Variable retention with event holds — a retention clock that starts when the hold is released, so "seven years after closure" becomes expressible for the first time | S3 Object Lock | **#28** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-s3-object-lock-variable-retention/) |
| Mutual TLS for backend integrations — bring your own client certificate for the backend leg, not just the client leg | API Gateway | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-api-gateway-mutual-tls-backend/) |
| CVE-2026-84942 — stored XSS via Vega expression function bypass in OpenSearch Dashboards | OpenSearch | open | Med-High | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-102-aws/) |
| Recovery options and MFA for third-party logins | AWS Builder ID | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/aws-builder-id-recovery-mfa-third-party/) |
| Custom plugins for InfluxDB 3 | Timestream | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/timestream-influxdb-custom-plugins/) |
| Direct ingestion to long-term memory | Bedrock AgentCore | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/agentcore-memory-direct-ingest) |
| Four new features for Dynamic Image Transformation | CloudFront | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/dynamic-image-transfromation-adds-new-features/) |
| Nx Plugin for AWS — scaffolding for full-stack applications | Developer tooling | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/nx-plugin-for-aws/) |
| Resource fallback order for WDL workflows | HealthOmics | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/aws-healthomics-resourcefallback-wdl/) |
| GPT-6 Astra GA on Bedrock; SageMaker Feature Store UpdateRecord; Transform in GovCloud US-West; RDS for MariaDB community minor versions; RDS SQL Server CU and GDR updates | Bedrock, SageMaker, Transform, RDS | skipped | Low | — |

**Worth revisiting:** API Gateway backend mTLS is the strongest unwritten item
from this day. It closes the other half of a mutual-TLS story — API Gateway has
supported client-side mTLS for some time, and the backend leg was the gap. It
competes well on any quiet day.

---

## 7 September 2026 — no announcements; post #27 took a held item

Labor Day in the US. `fetch_week.py` returned **0 announcements in range** across
every feed. The only item dated 7 September was the AWS Weekly Roundup blog post,
which covers the preceding week rather than the day itself.

This is the case the rule above was written for: the day produced nothing, so
post #27 took the strongest available held item rather than padding.

**Which held item, and why not the highest-ranked one.** Amazon Linux 2027 is
still the strongest unwritten item on this file, and it stays held. The note
under 3 September says to write it once support dates are published rather than
while it is a preview with no end-of-life attached — and that condition is not
met. The preview material gives five years of standard support *once GA*, which
is a duration and not a date, and AL2023 has no revised end-of-life. So #27 took
Gateway Load Balancer TCP Reset, the next unwritten item by importance.

**A tooling note worth keeping.** The Weekly Roundup lists Amazon Linux 2027 in
its 7 September edition, which briefly looked like an announcement the feed had
missed. It was not: the What's New item is dated **3 September**, and the roundup
was reporting the prior week. Checking the announcement's own posted date rather
than the date of the article citing it is what settled it, and is worth doing
every time a roundup appears to surface something `fetch_week.py` did not.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| *(no announcements — US public holiday)* | — | — | — | — |

---

## 3 September 2026 — covered by post #25

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Multi-source replication and delayed replication, 8.4.8+ — a binlog replica that intentionally lags, recovering from a valid destructive statement by stopping before it applies and promoting, without a full restore | Aurora MySQL | **#25** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-aurora-mysql-multisourcerep-delayedrep/) |
| Amazon Linux 2027 in public preview — a new major release starts the clock on the current one | Amazon Linux | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/announcing-amazon-linux-2027/) |
| CVE-2026-85012 — OS command injection in the CodeCatalyst blueprints SDK | CodeCatalyst | open | Med-High | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-095-aws/) |
| TCP Reset for faster failure recovery — appliance failover stops waiting for timeouts | Gateway Load Balancer | **#27** | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/aws-gateway-load-balancer-tcp-reset/) |
| PrivateLink for FIPS endpoints | S3 | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-s3-privatelink-fips-endpoints) |
| Managed Daemons support non-critical daemons — a sidecar that can fail without taking the task with it | ECS | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/ecs-managed-daemons-non-critical/) |
| API support for flat-rate pricing plans | CloudFront | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/cloudfront-flat-rate-pricing-plans-api/) |
| CVE-2026-85028 — temporary file in a directory with insecure permissions | AWS FPGA Development Kit | open | Low-Med | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-096-aws/) |
| Aurora MySQL 8.4.8 GA; Redshift rg.large single-node; SES S/MIME signing; MWAA CloudWatch monitoring; SageMaker Workflows Python and Bash operators; Quick Max; WorkSpaces Blackwell GPUs; Transform FSx ONTAP GA; P6-B200 Hyderabad and P6-B300 Jakarta | Aurora, Redshift, SES, MWAA, SageMaker, Quick, WorkSpaces, Transform, EC2 | skipped | Low | — |

**Worth revisiting:** Amazon Linux 2027 entering preview is the strongest
unwritten item and has a long tail — a new major release resets the support
clock on AL2023, and the lifecycle inventory argument from arch #40 applies
directly. Worth writing once the support dates are published rather than now,
while it is still a preview with no end-of-life dates attached.

---

## 2 September 2026 — covered by post #24

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| SnapStart for container image functions — Java 11+, Python 3.12+, .NET 8+, images up to 10 GB; the packaging used by the functions with the heaviest init | Lambda | **#24** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/07/aws-lambda-snapstart-container/) |
| 60 new resource types recorded — an account recording all supported types picks these up automatically, with the cost that implies | Config | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/aws-config-new-resource-types/) |
| Managing identity source transition for IAM Identity Center (Security Blog) — moving between identity sources without losing assignments | IAM Identity Center | open | Med-High | [link](https://aws.amazon.com/blogs/security/managing-identity-source-transition-for-aws-iam-identity-center/) |
| CVE-2026-84851 — uncontrolled recursion in the Ion reader, Amazon Ion-C before 1.1.6 | Ion-C | open | Medium | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-094-aws/) |
| Agentic CX designer reaches GA | Connect Customer | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/agentic-cx-designer/) |
| Gateway Load Balancer TCP Reset to reduce traffic interruptions (Networking Blog) | Gateway Load Balancer | open | Medium | [link](https://aws.amazon.com/blogs/networking-and-content-delivery/reduce-traffic-interruptions-with-gateway-load-balancer-tcp-reset/) |
| Second-generation Outposts racks reach the GovCloud (US) Regions | Outposts | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/aws-outposts-govcloud-us-regions/) |
| Tool settings and MCP sync for connectors; Unified Studio CI/CD notebook promotion; Web Search in GovCloud; UXC in all commercial Regions; Connect Malay evaluations; RDS SQL Server trace flags | Quick, SageMaker, Bedrock, Connect, RDS | skipped | Low | — |

**Worth revisiting:** the Config resource-type expansion is the strongest
unwritten item and connects directly to arch #40 and #41 — an account recording
all supported types starts recording 60 more without anyone deciding to, which
is the right default and a cost change nobody approved. Worth a post that puts a
number on it.

---

## 1 September 2026 — covered by post #23

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| CVE-2026-83551 — HMAC signing key stored in cleartext in pipeline definitions, readable via `DescribePipeline`; a describe permission becomes code execution in another user's pipeline context. Fixed 3.11.0 / 2.256.0, and the fix needs a `pipeline.upsert()` per pipeline | SageMaker Python SDK | **#23** | High | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-093-aws/) |
| Warm-up periods for alarms — delay evaluation for 1 to 2,880 minutes after creation, ending early once the evaluation window fills | CloudWatch | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-cloudwatch-alarms-warmup-period) |
| Protecting more than 1,000 S3 buckets per account | AWS Backup | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/aws-backup-more-than-1000-s3-buckets/) |
| Dry run to validate API requests without executing them | Kinesis Data Streams | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-kinesis-data-streams-api/) |
| Database Insights extends to self-managed PostgreSQL on EC2 | CloudWatch | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/database-insights-self-managed-postgresql/) |
| Claude Fable 5.1 available on AWS | Bedrock | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/claude-fable-5-1-aws/) |
| MCP went stateless: is your MCP server deployment well-architected (Architecture Blog) | MCP / Well-Architected | open | Medium | [link](https://aws.amazon.com/blogs/architecture/mcp-went-stateless-is-your-aws-mcp-server-deployment-well-architected/) |
| Apache Airflow 3.3.1 | MWAA | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-mwaa-apache-airflow-3-3-1/) |
| Custom apps from natural language; Deadline Cloud job bundle sharing; Connect dashboard compact mode; RDS Custom SQL Server CU and GDR | Quick, Deadline Cloud, Connect, RDS Custom | skipped | Low | — |

**Worth revisiting:** CloudWatch alarm warm-up periods is the strongest unwritten
item and is a genuinely good architecture topic — every team has worked around
alarms firing during startup by lengthening evaluation periods, which suppresses
false positives by trading away detection latency. A native warm-up separates
the two concerns, and the 1-to-2,880-minute range plus the early-exit default
are worth a proper post. It does not age.

---

## 31 August 2026 — covered by post #22

A heavy Monday: 19 announcements, the most in a single day since 19 August.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| GA — private governed catalog for agents, tools, skills and MCP servers; org-wide auto-detection, approval lifecycle, native MCP endpoint, 5 Regions | AWS Agent Registry | **#22** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-agent-registry-generally-available) |
| Agents and MCP servers from the registry surfaced in Amazon Quick — the consumer half of the item above | AWS Agent Registry | cited in #22 | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-agent-registry-agents-mcp-servers-quick/) |
| R9g and R9gd memory optimized instances on Graviton5 — a new processor generation, with its own News Blog post | EC2 | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-ec2-r9g-and-r9gd-memory-optimized-instances-are-now-available/) |
| CVE-2026-83497 — unrestricted Java deserialization in the SQL plugin's cursor pagination; authenticated read/search is enough | OpenSearch | open | High | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-092-aws/) |
| Multicloud connectivity with Microsoft Azure — **Preview** | AWS Interconnect | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-announces-AWS-interconnect-multicloud-microsoft-azure-preview/) |
| Machine-to-machine authorization without a user pool domain | Cognito | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-cognito-get-client-token/) |
| Apache Iceberg v3 tables | Redshift | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-redshift-supports-apache-iceberg-v3) |
| IAM Identity Center authentication with enhanced VPC routing | Redshift | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-redshift-supports-idc-evr) |
| Direct major version upgrades to 8.0 | DocumentDB | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/documentdb-major-version-upgrade-8-0/) |
| Cross-region routing of contacts across two active Regions | Connect Global Resiliency | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-connect-global-resiliency-cross-region-routing/) |
| Recursive loop detection now in all commercial Regions | Lambda | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/lambda-recursion-regions) |
| Workload Credentials Provider as a one-click install for Linux and Windows | AWS | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/workload-credentials-provider-install/) |
| Cluster Insights for faster diagnosis of cluster status | OpenSearch | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/opensearch-cluster-status-insight/) |
| AI Toolkit for custom remediations | Automated Security Response | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/automated-security-response-adds-AI-toolkit/) |
| Active Directory domain join for Windows Server environments | Elastic Beanstalk | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/elastic-beanstalk-active-directory-domain-join/) |
| Connector restart support | MSK Connect | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-msk-connect-restart/) |
| 30% better performance and smarter scaling in additional Regions | Aurora Serverless | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-aurora-serverless-performance-improvement-additional-regions/) |
| Timestream for InfluxDB in 8 more Regions; WorkSpaces Applications in 3 more; Partner Revenue Measurement user agent expansion | Timestream, WorkSpaces, Partner | skipped | Low | — |

**Worth revisiting:** the Graviton5 R9g launch is the strongest unwritten item and
does not age quickly — a new processor generation is worth a proper price and
performance post once the pricing pages settle. The OpenSearch CVE was ranked
High and deliberately not taken: post #21 was already a security bulletin, and
two consecutive CVE posts would make the series read as a vulnerability feed. It
is in the September weekly's action list instead, which is the right home for
"patch this" without a deep-dive.

Saturday 29 August produced one announcement (Kinesis Data Streams delivery to
general purpose S3 buckets) and Sunday 30 August none.

---

## 28 August 2026 — covered by post #21

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| CVE-2026-81849 — path traversal in the `aws:downloadContent` plugin; restricted SendCommand callers write files as root. Affects 2.0.767.0–3.3.4364.0, fixed 3.3.4515.0, no workaround | amazon-ssm-agent | **#21** | High | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-091-aws/) |
| CVE-2026-81838 — Zip Slip in awsdac 0.10–0.23, fixed 0.24; cited alongside #21 as the same defect class | awsdac | cited in #21 | Medium | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-090-aws/) |
| Data perimeter extended to the Management Console with Private Access (Security Blog) | Console / VPC | open | High | [link](https://aws.amazon.com/blogs/security/extend-your-data-perimeter-to-the-aws-management-console-with-private-access/) |
| Fine-grained access control — per-user and per-tenant memory isolation through AgentCore Gateway, Cedar policies over 12 Memory operations | Bedrock AgentCore Memory | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/agentcorememory-fine-grained-access-control) |
| Flexible namespace variables — the other half of the isolation story, same day | Bedrock AgentCore Memory | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/agentcorememory-flexible-namespaces) |
| CloudWatch agent adds journald log support | CloudWatch | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-cloudwatch-agent-journald/) |
| Aurora MySQL 3.13, compatible with MySQL 8.0.45, GA | Aurora | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-aurora-mysql-313-available/) |
| Detect stalled S3 live replication before it becomes a storage bill (Storage Blog) | S3 | open | Medium | [link](https://aws.amazon.com/blogs/storage/detect-stalled-amazon-s3-live-replication-to-prevent-unexpected-storage-costs/) |
| Continuous modernization pipeline with AWS Transform custom (DevOps Blog) | AWS Transform | open | Medium | [link](https://aws.amazon.com/blogs/devops/build-your-own-continuous-modernization-pipeline-with-aws-transform-custom/) |
| FedRAMP Class C scope | AWS Transform | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-transform-fedramp-class-c/) |
| Batch write and discover records in Feature Store; Multi-AZ HA with Inference Components (ML Blog) | SageMaker | skipped | Low-Med | — |
| C8gn in Paris; P6-B300 in additional Regions; Grok 4.6 on Bedrock in GovCloud; Decathlon Chronos-2 case study; Razor Group lakehouse case study | EC2, Bedrock, Big Data | skipped | Low | — |

**Worth revisiting:** the two AgentCore Memory items are one story — per-tenant
memory isolation, with namespaces as the shape and Cedar policies as the
enforcement — and should be written as a single post, not two. The Management
Console data perimeter item is the strongest unwritten security topic of the
day and does not age quickly.

---

## 27 August 2026 — covered by post #20

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Foreign key constraints on new and existing tables; NO ACTION/RESTRICT/CASCADE/SET NULL/SET DEFAULT, MATCH FULL/SIMPLE, deferrable | Aurora DSQL | **#20** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aurora-dsql-foreign-key-constraints/) |
| Recovery Plans for orchestrated application recovery — ordering and dependencies across waves | Elastic Disaster Recovery | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/elastic-disaster-recovery-plans/) |
| Cross-Region and cross-account backup copy | FSx for NetApp ONTAP | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/fsx-ontap-cross-region-backup-copy/) |
| Cross-Region and cross-account backup support for FSx for NetApp ONTAP — the AWS Backup half of the pair above | AWS Backup | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-backup-amazon-fsx-netapp-cross-account-region/) |
| Streaming ingestion accepts 10MiB records from Kinesis Data Streams | Redshift | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/redshift-streaming-supports-kds-10mib-records) |
| Agent Toolkit for AWS integration for AI-assisted warehouse management | Redshift | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/redshift-agenttoolkit-for-ai-assisted-datawarehouse-mgmt) |
| Guardrails extended to tool interactions via the Strands Agents SDK (Security Blog) | Bedrock | open | Medium | [link](https://aws.amazon.com/blogs/security/extend-amazon-bedrock-guardrails-to-tool-interactions-using-the-strands-agents-sdk/) |
| Geospatial and variant types in Iceberg v3 on Glue 6.0 (Big Data Blog) | Glue | open | Medium | [link](https://aws.amazon.com/blogs/big-data/build-with-geospatial-and-variant-types-in-iceberg-v3-on-aws-glue-6-0/) |
| AgentCore expands to two new Regions | Bedrock | skipped | Low-Med | — |
| X8i in Milan and Spain; EVS adds i7i.metal-48xl; Connect Cape Town analytics and scheduling metric refresh; Cosmos3 and Muse-Glimmer/Qwen models on JumpStart | EC2, EVS, Connect, SageMaker | skipped | Low | — |

**Worth revisiting:** Elastic Disaster Recovery Recovery Plans is the strongest
unwritten item of the day — orchestrated, dependency-ordered recovery is a real
architecture topic and DR has had one post (#8, Route 53 ARC) in the whole
series. The two FSx/Backup items are one story told twice and should be written
as a single post on cross-account backup isolation, not as two.

---

## 26 August 2026 — covered by post #19

Six announcements, three of them Amazon Connect items or Region expansions.
A thin day; the top item still earned the slot on its own merits.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| `AdminDeleteSoftwareToken` — admin API to reset a user's TOTP MFA | Cognito | **#19** | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-cognito-totp-reset/) |
| Memory usage controls, automatic or user-defined | Mountpoint for S3 | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/mountpoint-for-S3-adds-memory-usage-controls) |
| Cross-Region backup copy and logically air-gapped vault for DocumentDB, nine more Regions | AWS Backup | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-backup-cross-region-air-gapped-docdb/) |
| Glue 5.1 in European Sovereign Cloud Region | Glue | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-glue-5-1-european-sovereign-cloud) |
| Unplanned shrinkage in agent schedules | Connect | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-connect-customer-unplanned-shrinkage/) |
| Points-based scoring in performance evaluations | Connect | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-connect-customer-points-based-scoring-evaluations/) |

**Why Cognito won a thin day.** The previous recovery path for a lost TOTP
device was recreating the account, so the gap being closed was unusually large
for a single API operation. The post's substance is not the operation though —
it is that the outcome branches. `AdminDeleteSoftwareToken` removes the software
token *and* the TOTP preference but leaves other registered factors intact, so
an account with SMS registered is silently downgraded rather than reset, and the
API returns an empty HTTP 200 either way.

**Mountpoint is the strongest held item from this day.** It would have broken a
run of three identity-adjacent posts (#17 EKS OIDC, #18 Lambda resource-based
policies, #19 Cognito MFA) and is worth a slot on a day the news is thinner
still.

**Non-announcement items worth noting from the same day's blogs**, held here
because they are AWS engineering posts rather than launches: in-place
ZooKeeper-to-KRaft cluster upgrades for MSK, break-glass access for EKS when
federated identity fails, and cross-service signal correlation for detecting
multi-stage attacks. None are announcements, so none belong in a weekly
inventory, but each is a viable deep-dive subject.

---

## 25 August 2026 — covered by post #18

Fourteen announcements plus 11 blog posts and one security bulletin. Tuesday's
news, and the only item that changes an architecture rather than a
configuration: Lambda functions accepting full IAM resource-based policies. The
announcement sells it as flexibility and omits the part that matters
operationally — `PutResourcePolicy` replaces the entire existing policy,
including every statement S3, EventBridge, SNS and API Gateway appended through
`AddPermission` when their triggers were configured.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Full IAM resource-based policies on functions — Deny, multiple principals, all condition keys | Lambda | **#18** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-lambda-full-iam-resource-based-policies/) |
| Capacity Reservation Resource Groups accept Capacity Blocks and interruptible reservations | EC2 | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/capacity-reservation-resource-groups-ec2) |
| MicroVMs support PrivateLink | Lambda | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/lambda-microvms-supports-privatelink) |
| CVE-2026-78379 — consent bypass in Strands Agents Tools `python_repl` | Security bulletin | open | Med-High | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-089-aws/) |
| Managed runtimes in public preview for Node.js 26 and Python 3.15 | Lambda | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-lambda-node-js-python-public-preview/) |
| Batch runs on ECS Managed Instances | Batch | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-batch-on-ecs-managed-instances/) |
| Java plugin for the AWS SDK | IAM Roles Anywhere | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/iam-roles-anywhere-java/) |
| Managed external secrets for Cisco Security Platform and Netskope | Secrets Manager | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/secrets-manager-cisco-netskope/) |
| Native InfluxDB routing for time-series data | IoT Core | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-iot-core-influxdb/) |
| Cross-cloud analytics with S3 Tables and BigQuery, parts 1 and 2 — part 2 is Lake Formation-based | Big Data blog | open | Medium | [link](https://aws.amazon.com/blogs/big-data/enable-cross-cloud-analytics-with-amazon-s3-tables-and-google-bigquery-part-2-access-control-with-lake-formation/) |
| Enhanced DDoS Protection | GameLift Servers | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-gamelift-servers-enhanced-ddos-protection) |
| Customer profile updates on open cases | Connect | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-connect-cases-flexible-profiles/) |
| PostgreSQL 18.6/17.11/16.15/15.19/14.24; latest SQL Server CU; Oracle July 2026 RU | RDS | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-rds-postgresql-18-6-17-11-16-15-15-19-14-24/) |
| M8i and M8i-flex in Canada West (Calgary) | EC2 | skipped | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/ec2-m8i-m8i-flex-canada-west/) |

**Worth revisiting:** the Capacity Reservation Resource Groups change is the
strongest held item from this day. Mixing Capacity Blocks for ML, interruptible
ODCRs and standard ODCRs in one group with a prioritisation order and automatic
fallback to On-Demand is a real capacity-planning pattern, and the announcement
does not explain what happens at the boundaries between reservation types.

---

## 24 August 2026 — covered by post #17

Nine announcements plus 12 blog posts. Monday's news, and a genuinely
architectural winner: EKS lifting the one-external-OIDC-provider-per-cluster
limit to ten. The announcement omits all three of the things that decide how you
plan it — a Kubernetes 1.32 floor, a 12 KB configuration budget shared by all
ten providers, and the fact that `usernamePrefix` stops being cosmetic the
moment a second directory exists.

The version floor turned out to be smaller than it reads. Checked against the
release calendar, 1.31 is the only still-runnable version excluded, and its
extended support ends 26 November 2026 — so the gate is a deadline the estate
already had.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Multiple external OIDC identity providers per cluster, up to 10 | EKS | **#17** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-eks-multiple-oidc-providers) |
| Automatic detection and repair of container instances with impaired agent connectivity | ECS | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-ecs-agent-connectivity-health) |
| Shared DNS views for multi-account environments with Route 53 Global Resolver | Route 53 | open | Med-High | [link](https://aws.amazon.com/blogs/networking-and-content-delivery/shared-dns-views-for-multi-account-environments-with-amazon-route-53-global-resolver/) |
| CloudFront Functions unified logging | CloudFront | open | Medium | [link](https://aws.amazon.com/blogs/networking-and-content-delivery/cloudfront-functions-unified-logging/) |
| MLflow now supports customer managed keys | SageMaker | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/sagemaker-mlflow-custom-keys) |
| Preserving RAM shares and Lake Formation permissions through an Organizations migration | AWS Organizations | open | Medium | [link](https://aws.amazon.com/blogs/architecture/how-a-global-payment-processor-preserved-aws-ram-shares-and-lake-formation-permissions-during-an-aws-organizations-migration/) |
| PostgreSQL 18.4, 17.10, 16.14, 15.18 and 14.23 | Aurora | skipped | Low-Med | Minor version support |
| Enhanced support for Ray | SageMaker HyperPod | skipped | Low-Med | Narrow audience |
| GPT-5.6 Terra and Luna in GovCloud (US) | Bedrock | skipped | Low | Region expansion |
| MySQL minor version 8.4.11; ParallelCluster 3.16 on-node diagnostics; Connect information extraction | RDS, ParallelCluster, Connect | skipped | Low | — |

**Worth revisiting:** the ECS agent-connectivity repair item is the strongest
held candidate from this day. An instance whose agent has lost connectivity but
whose EC2 status checks still pass is the classic ECS failure that looks healthy
from every direction except the one that matters, and automatic remediation of
it is worth a post on its own. Route 53 Global Resolver shared DNS views is the
other: multi-account DNS is solved badly almost everywhere.

---

## 21 August 2026 — covered by post #16

A thin day: six announcements plus 15 blog posts, with one clear winner. Three
security bulletins, against the 85 the feed reported for 20 August — which
confirms that count was the feed-generation-timestamp artifact and not a real
day of bulletins.

Glue 6.0 was chosen on merit, and the migration guide turned out to contradict
the launch post in two useful ways: Python is 3.13 rather than 3.12, and the
Iceberg v3 headline is narrower than announced — Athena cannot read v3 tables
at all.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| 6.0 GA — Spark 4.1.1, Iceberg v3, 30% price reduction | Glue | **#16** | High | [link](https://aws.amazon.com/blogs/aws/aws-glue-6-0-now-available-with-30-lower-price-and-full-apache-iceberg-v3-support/) |
| Reduced pricing for OpenAI GPT-5.6 Sol | Bedrock | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/bedrock-openai-gpt-56-sol-reduced-pricing/) |
| Argo CD capability now supports custom configuration | EKS | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-eks-argo-cd-configuration) |
| Open and click tracking override parameters | SES | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-ses-adds-open-click-tracking-override/) |
| Client-side network failure visibility with NEL | CloudFront | open | Medium | [link](https://aws.amazon.com/blogs/networking-and-content-delivery/gain-visibility-into-client-side-network-failures-with-nel/) |
| Managers can chat with their data | Connect | skipped | Low-Med | Feature announcement |
| Automatic download status tracking in Monitor | Deadline Cloud | skipped | Low | Narrow |

**Worth revisiting:** SES open and click tracking overrides. Link rewriting for
click tracking breaks more transactional mail than people expect — it changes
the URL a recipient sees, and per-message control over it is the kind of thing
teams have previously solved by running a second configuration set. NEL is the
other one worth a look: client-side failures are the errors that never reach
your logs at all, which makes them the ones nobody has numbers for.

---

## 20 August 2026 — covered by post #15

Twelve announcements plus 15 blog posts. The held Network Firewall item from
17 August finally became writable: AWS published a Security Blog post for it,
which is the documentation whose absence blocked it three days ago.

A note on the feed: `fetch_week.py` reported 85 security bulletins dated
20 August. That is the feed-generation-timestamp artifact — the bulletins feed
stamps every entry with the fetch time rather than its publication date, the
same fault documented for the GCP bulletins feed. Those were excluded from the
ranking and should be excluded from the weekly inventory too.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Rule hit count — on by default, free, all Regions except UAE and Bahrain | Network Firewall | **#15** | High | [link](https://aws.amazon.com/blogs/security/aws-network-firewall-now-supports-rule-hit-count/) |
| Inbound prefix controls and higher prefix scale | Direct Connect | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-direct-connect-new-prefix-controls) |
| Certificate authority (CA) rotation with automated lifecycle management | EKS | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-eks-certificate-authority-ca-rotation-automated-lifecycle-management) |
| Origin Access Control for S3 Multi-Region Access Points | CloudFront | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-cloudfront-oac-s3-mrap) |
| RDS Switchover Read Replica execution block | ARC Region switch | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/region-switch-rds-switchover-execution-block/) |
| Default SSM parameter now tracks the latest kernel | Amazon Linux | open | Medium | [link](https://aws.amazon.com/blogs/compute/amazon-linux-default-ssm-parameter-will-now-track-the-latest-kernel/) |
| Customer managed keys | Timestream for InfluxDB | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-timestream-influxdb-cmk/) |
| Long-term system table retention with S3 Tables | Redshift | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/redshift-long-term-system-table-retention/) |
| New Local Zone in Las Vegas, Nevada | Local Zones | skipped | Low | Footprint expansion |
| C8gd/M8gd/R8gd and P6-B300 in additional Regions | EC2 | skipped | Low | Region expansions |
| Category-based notifications, multi-channel delivery for partners | Marketplace | skipped | Low | Partner tooling |
| Partner Central agents MCP Server supports OAuth with AWS Sign-In | Partner Central | skipped | Low | Partner tooling |

**Worth revisiting:** Direct Connect inbound prefix controls is now the
strongest held item. Prefix limits are a constraint people actually hit on
hybrid designs, and a control that filters what a customer gateway can
advertise changes who can break your routing. The Amazon Linux SSM parameter
change is quieter but sharper than it looks — it changes behaviour under
automation that nobody will re-read.

---

## 19 August 2026 — covered by post #14

Sixteen announcements, no security bulletins, 14 blog posts. Third IAM item in
four days: role manager, Policy Autopilot, and now the managed-policy quota.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Managed policies per role: 20 by default, 25 max; users and groups unchanged | IAM | **#14** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-iam-quota-increase/) |
| Cost Anomaly Detection supports third-party models on Bedrock | Cost Management | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-cost-anomaly-detection-bedrock-3P/) |
| Trusted identity propagation for notebooks | SageMaker | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-sagemaker/) |
| FIPS-compliant private connectivity for Tape and Volume Gateway | Storage Gateway | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/storage-gateway-fips-privatelink/) |
| Log group tag propagation in centralization | CloudWatch | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-cloudwatch-centralization-tag-propogation/) |
| GeoIP, RDS and XML processors for pipelines | CloudWatch | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/cloudwatch-geoip-rds-xml/) |
| External Web Access for Web Search | Bedrock | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-bedrock-web-access-web-search/) |
| New Availability Zone in Europe (London) | AWS Global | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-new-availability-zone-europe/) |
| Deny by default for custom permissions | Amazon Quick | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-quick-deny-by-default/) |
| Marketplace support for Lightsail | Marketplace | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-marketplace-launch-ami-amazon-lightsail) |
| Web Search domain and date filtering, Europe and Asia Pacific | Bedrock AgentCore | skipped | Low-Med | incremental |
| In-console monitoring | WorkSpaces Applications | skipped | Low-Med | — |
| Lambda MicroVMs +5 Regions; R8a Taipei; OpenSearch Ingestion GovCloud; Grok 4.6 | various | skipped | Low | Region and catalogue expansions |

**Worth revisiting:** Storage Gateway FIPS over PrivateLink is the strongest held
item. Narrow audience, but FIPS plus private connectivity is a combination
regulated environments actively wait for, and it is rarely written about.

---

## 18 August 2026 — covered by post #13

Eleven announcements, two security bulletins, ~14 blog posts. Second IAM item in
two days: Monday gave role manager creating roles, Tuesday gives a tool that
derives policy from a Terraform plan.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Policy Autopilot accepts Terraform plan files, scoped to the plan's CRUD functions | IAM | **#13** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/iam-policy-autopilot-now-supports-terraform-plan-files) |
| AgentCore payments reaches GA | Bedrock AgentCore | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/bedrock-agentcore-payments-ga/) |
| Supply Chain Security added as the tenth category | Security Hub Extended | open | Med-High | [link](https://aws.amazon.com/blogs/security/security-hub-extended-adds-supply-chain-security-as-its-tenth-category/) |
| CVE-2026-75935 / 75936 — memory-amplification denial of service in ion-java | Amazon ion-java | open | Med-High | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-083-aws/) |
| Identity federation to external services in European Sovereign Cloud | IAM | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-iam-european-sovereign-cloud/) |
| CVE-2026-75897 — uncontrolled resource consumption, OpenSearch Dashboards | OpenSearch | open | Medium | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-082-aws/) |
| Nested virtualization | WorkSpaces | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/nested-virtualization-workspaces/) |
| August critical security patch updates | Corretto | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-corretto-august-2026-security-updates) |
| PythonOperator and BashOperator support | MWAA Serverless | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/mwaa-serverless-pythonoperator-bashoperator/) |
| Data profiling and anomaly detection | SageMaker Unified Studio | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/05/smus-data-profiling) |
| PostgreSQL 19 Beta 3 in the preview environment | RDS | skipped | Low-Med | beta, preview environment |
| R8i in Israel (Tel Aviv); S3 Metadata in GovCloud; Bedrock OpenAI in India | EC2, S3, Bedrock | skipped | Low | Region expansions |

**Worth revisiting:** the ion-java CVEs. Ion is embedded in more AWS SDK paths
than most teams realise, so "do we even use this?" is a real question and a
short post could answer it usefully.

---

## 17 August 2026 — covered by post #12

Ten announcements plus 14 blog posts. The strongest item could not be written:
Network Firewall stateful rule hit counts has no documentation yet — the
CloudWatch metrics page lists no such metric and four candidate doc URLs
redirect — so post #12 took the sign-in change instead.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Stateful rule hit counts — enabled by default, all Regions except UAE and Bahrain | Network Firewall | **#15** (20 Aug, once documented) | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-network-firewall-stateful-rule-hit-counts/) |
| Redesigned sign-in: email entry point, third-party providers, session page | AWS Sign-In | **#12** | Med-High | [link](https://aws.amazon.com/blogs/security/updates-to-your-aws-sign-in-experience/) |
| Batch instance termination | EC2 Auto Scaling | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-ec2-auto-scaling-batch-termination) |
| Cross-Region Inferencing for OpenAI models, expanded API support | Bedrock | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-bedrock-cross-region-openai-v2/) |
| Custom domain names for Provisioned clusters | MSK | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/17/amazon-msk-custom-domain-names/) |
| Automatic semantic enrichment for VPC domains | OpenSearch | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-opensearch-service-vpc/) |
| Replication rules per registry raised to 25 | ECR | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-ecr-increased-replication-rules-limit) |
| Built-in visual file editor | CloudShell | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-cloudshell-visual-file-editor/) |
| Routing steps and agent proficiency reporting | Connect | skipped | Low-Med | — |
| R8i and R8i-Flex in Canada West; Quick M365 extensions GA | EC2, Quick | skipped | Low | Region and GA expansions |

**Worth revisiting:** ~~Network Firewall hit counts~~ — **written as post #15
on 21 August**, once AWS published a Security Blog post for it. Holding it for
three days was correct: the announcement alone could not be verified, and the
documentation turned out to contain the part that mattered — hit counts derive
from alert logs, so pass rules and stateless rules report zero while fully
live. Writing it on the announcement would have produced a post recommending
exactly the deletion that breaks production.

---

## 14 August 2026 — no daily deep-dive; covered in weekly #2's inventory

Three announcements. None became a daily: Saturday's slot went to a held item
instead. All three are in weekly #2 (10–14 August), which published the same
morning, so they are covered — they are held here only as candidates for a
future daily deep-dive, not because anything is missing from the record.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Managed Dashboards — five preconfigured cost dashboards, no setup, no cost | Billing & Cost Management | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-billing-and-cost-management-managed-dashboards/) |
| Click tracking supports custom URL paths for mobile app deep linking | SES | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-ses-supports-customurl-deeplinking) |
| Oracle Application Express (APEX) 26.1 support | RDS for Oracle | skipped | Low | version bump |

**Worth revisiting:** Managed Dashboards is the strongest of the three. Five
read-only dashboards arrive populated with account data, and duplicating one to
edit it forks it away from the version AWS maintains, with no drift signal.

---

## 13 August 2026 — nothing outranked the held EKS item; post #10 took that

Eight announcements, none architectural. The best of them, S3 returning more
policy detail in access denied messages, is a genuine quality-of-life fix and is
held as the strongest open item.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Additional policy details in access denied error messages | S3 | **#11** | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/s3-additional-policy-details-access-denied-error-messages/) |
| CLI, administration controls, faster connections | Client VPN | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-client-vpn-cli/) |
| CVE-2026-18428 — async query validation bypass in the OpenSearch SQL plugin | OpenSearch | open | Med-High | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-081-aws/) |
| Switch from e-mail to DNS validation on an existing certificate | Certificate Manager | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/AWS-Certificate-Manager-Email-DNS-Switch) |
| Minimum aggregation thresholds in custom analysis rules | Clean Rooms | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-clean-rooms-minimum-aggregation-custom-analysis-rules) |
| Spot Placement Score now includes Local Zones | EC2 | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/spot-placement-score-local-zones/) |
| Claude Opus 5 available in GovCloud (US) | Bedrock | skipped | Low-Med | Region expansion |
| Daybreak Red and Daybreak Blue from OpenAI on Bedrock | Bedrock | skipped | Low | catalogue addition |
| Microsoft 365 extensions GA | Amazon Quick | skipped | Low | — |

**Worth revisiting:** the ACM e-mail-to-DNS validation switch is small but removes
a long-standing migration annoyance — e-mail-validated certificates previously
had to be reissued to move to DNS validation.

---

## 12 August 2026 — covered by post #9

First run on the widened source list: 6 What's New announcements, 2 security
bulletins and 17 service-blog posts across 19 feeds. Two items shipped with a
same-day AWS deep-dive blog, which is the signal that separated them from the
rest.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Role manager creates roles from AWS managed templates; Lambda template attaches `PowerUserAccess` | IAM | **#9** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-iam-role-manager) |
| Control plane parameters configurable — scheduler, controller manager, API server | EKS | **#10** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-eks-control-plane-configuration-parameters) |
| CVE-2026-19311 — missing authorization in OpenSearch Alerting plugin | OpenSearch | open | Med-High | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-078-aws/) |
| Forensic container checkpointing for incident response | EKS | open | Med-High | [link](https://aws.amazon.com/blogs/containers/forensic-container-checkpointing-on-amazon-eks/) |
| CVE-2026-19642 / 19643 — Base64 decoder memory safety in AWS SDK for C++ | AWS SDK | open | Medium | [link](https://aws.amazon.com/security/security-bulletins/rss/2026-080-aws/) |
| Deny by default for custom permissions | Amazon Quick | open | Medium | [link](https://aws.amazon.com/whats-new/2026/08/amazon-quick-deny-by-default-permissions/) |
| Burst to Region — overflow Outposts workloads to EC2 | Outposts | open | Medium | [link](https://aws.amazon.com/blogs/compute/burst-to-region-overflow-aws-outposts-workloads-to-amazon-ec2/) |
| Aurora PostgreSQL major-version migration with live Debezium CDC connectors | Aurora | open | Medium | [link](https://aws.amazon.com/blogs/database/migrate-amazon-aurora-postgresql-across-major-versions-with-active-debezium-cdc-connectors-using-native-logical-replication/) |
| Oracle Exadata on Exascale for Oracle AI Database@AWS | Oracle@AWS | open | Medium | [link](https://aws.amazon.com/blogs/database/introducing-oracle-exadata-on-exascale-for-oracle-ai-databaseaws/) |
| Data loss prevention with Microsoft Purview | Amazon Quick | open | Low-Med | [link](https://aws.amazon.com/whats-new/2026/08/amazon-quick-dlp-purview/) |
| Interactive map view for Regions and Local Zones | Global View | skipped | Low | console UI only |
| Manual assignment of queued agent-first callbacks | Connect | skipped | Low | — |
| Bedrock cost attribution part 2, Athena and CUDOS | Bedrock | skipped | Low-Med | how-to, not a change |
| Storage Lens + Kiro CLI cost reduction case study | S3 | skipped | Low | customer case study |
| Hybrid ML inferencing with FSx for NetApp ONTAP | FSx | skipped | Low-Med | how-to, not a change |

**Worth revisiting:** EKS control plane configuration is the strongest held
item and the better pure-engineering story — EKS has never exposed scheduler,
controller manager or API server tuning on a managed control plane. It lost
only because IAM reaches every reader and the `PowerUserAccess` default is a
live security decision. Write it before it ages out.

**Correction logged:** the initial ranking described role manager as on by
default. It is not — an administrator enables it once in IAM account settings,
and what happens automatically is its behaviour thereafter inside supported
consoles. Caught by checking AWS's security blog against the announcement
before writing.

---

## 11 August 2026 — a thin day; post #8 used a held item instead

Nine announcements, mostly SageMaker JumpStart catalogue additions and one
Region expansion. Nothing outranked the held AWS Backup item from 6 August, so
post #8 took that instead. This is what the backlog is for.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Managed external secrets for Jenkins and SonarQube, no rotation code | Secrets Manager | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/secrets-manager-integration-jenkins-sonarqube/) |
| IAM principal cost allocation extended to the bedrock-mantle endpoint | Bedrock | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-bedrock-expands-iam-principal-cost-allocation-bedrock-mantle/) |
| Export privacy-enhanced analysis logs for SQL | Clean Rooms | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-clean-rooms-export-analysis-log-sql) |
| MariaDB 12.3 support | RDS for MariaDB | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-rds-mariadb-1232-available/) |
| One-click access to SageMaker Unified Studio from the console | AWS Glue | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/smus-glue-access) |
| Performance dashboard for Cases | Connect | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-connect-cases-dashboard/) |
| LocateAnything-3B, Qwen-AgentWorld-35B, Qwen3.5-122B; NVIDIA Nemotron 3.5 Lightning | SageMaker JumpStart | skipped | Low | catalogue additions, 2 announcements |
| R8a in Canada (Central) | EC2 | skipped | Low | — |

**Worth revisiting:** Secrets Manager for Jenkins and SonarQube was the best of
the day and is a genuine operational win — rotation for third-party CI tokens
with no custom Lambda. Held only because the AWS Backup item outranked it.

---

## 10 August 2026 — covered by post #7

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Application status checks — 4th check type, HTTP/HTTPS, Auto Scaling replaces impaired | EC2 | **#7** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-ec2-application-status-checks) |
| UEFI boot mode now preserved for Linux servers | Elastic Disaster Recovery | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-drs-linux-uefi) |
| Up to 10,000 collections per collection group | OpenSearch Serverless | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-opensearch-serverless-supports-10000-collections-per-collection-group/) |
| Service-managed shader caching | GameLift Streams | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/Amazon-GameLift-Streams-Shader-Caching/) |
| FLUX.2-small-decoder, gemma-4-12B-it; langcache-embed-v3-small, Mellum2-12B, LightOnOCR-2-1B; GLM-5.2 FP8, Nemotron-Nano-12B-v2, GLM-OCR | SageMaker JumpStart | skipped | Low | model catalogue additions, 3 announcements |
| High Memory U7i in South America (São Paulo) | EC2 | skipped | Low | — |

**Worth revisiting:** Elastic Disaster Recovery preserving UEFI boot mode is the
classic silent-failure fix — servers that replicate fine and then fail to boot
after failover. Narrow audience, real pain.

**Event news for the weekly:** the 10 August AWS Weekly Roundup covers the AWS
Heroes Summit, plus Dogwood and Kiro Crew. First event news since the series
started — belongs in the Saturday roundup.

---

## 7 August 2026 — covered by post #6

A thin day: only five qualifying items. The winner was clear, but on a day like
this the held items above are worth re-reading before defaulting to the news.

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| BGP route protection monitoring and delegated RPKI for BYOIP | VPC IPAM | **#6** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-vpc-ipam-bgp-rpki-byoip/) |
| One-click multi-Region for new organization instances | IAM Identity Center | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-iam-identity-center-supports-one-click-multi-region-option-new-organization-instances) |
| Backup and restore, on-demand and automated, incremental | Timestream for InfluxDB | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/07/timestream-influxdb-backup-restore/) |
| Cognito available as a skill in the Agent Toolkit for AWS | Cognito | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-auth-agent-skill/) |
| R8i and R8i-Flex in Europe (Milan) | EC2 | skipped | Low | — |

**Worth revisiting:** the IAM Identity Center one-click item pairs naturally with
the 29 July multi-Region directory item still open above — together they would
make a single stronger post on Identity Center resilience than either alone.

---

## 6 August 2026 — covered by post #5

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Fractional GPU scheduling on G6f, 0.125/0.25/0.5 | ECS | **#5** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-ecs-fractional-gpu/) |
| Direct read-only access to backup data via S3 Access Points | AWS Backup for S3 | **#8** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-backup-amazon-s3-direct-access/) |
| AgentCore runtime instances GA, sessions up to 14 days | Bedrock AgentCore | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-bedrock-agentcore-runtime-instances-generally-available/) |
| Temporal policies and per-user rate limiting | Bedrock AgentCore | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/temporal-policies-agentcore/) |
| Kafka Authorizer Logs — denied requests with client IP and API | MSK | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-msk-kafka-authorizer-logs/) |
| Storage volume initialization visibility after restore | RDS | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-rds-storage-volume-initialization-visibility) |
| Graviton4 M8g, R8g, C8gn nodes | ElastiCache | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-elasticache-graviton4-m8g-r8g-c8gn/) |
| Console-to-IDE integration for Kiro and Cursor | Lambda | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-lambda-ide-kiro-cursor/) |
| `isBotEvent` field distinguishes automated opens and clicks | SES | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-ses-automated-email-interactions/) |
| Post-launch actions automated via Systems Manager | AWS Transform | open | Low-Med | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-transform-for-migrations-automates-post-launch-actions) |
| Enhanced observability metrics | WorkSpaces, WorkSpaces Applications | skipped | Low | — |
| Schema Registry in ten more Regions; G7 in Spain; air-gapped vaults for Neptune | Glue, EC2, AWS Backup | skipped | Low | — |
| Net payment terms on private offers; Security Agent email MFA; Quick multi-dataset | Marketplace, Security Agent, Quick | skipped | Low | — |

**Worth revisiting:** AWS Backup for S3 direct access is the strongest held item
— reading backups through `GetObject` without a restore changes DR, audit and
forensic patterns, and it carries a subtle operational catch: while an access
point is active the recovery point is protected from deletion, which interacts
with vault lifecycle. Held only because it is in select Regions.

---

## 5 August 2026 — covered by post #4

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Real-time vector search, 4096 dims, `SearchVectors` | DynamoDB | **#4** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-dynamodb-vector-search) |
| Scalable network bandwidth, 625 Mbps at 2 GB to 3,000 Mbps at 10 GB | Lambda | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-lambda-network-bandwidth/) |
| Serverless scales to 12 ACUs within a second, then to 256 | Aurora | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aurora-serverless-instant-12-acu-scaling) |
| Account access management optional for new org instances | IAM Identity Center | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-identity-center-accounts-optional/) |
| ETL anomaly detection now free, better predictions | Glue Data Quality | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-glue-data-quality-anomaly-detection-free) |
| AI Insights for pricing on listings | Marketplace | skipped | Low | — |
| Keyspaces in Canada West (Calgary) | Keyspaces | skipped | Low | — |

**Worth revisiting:** the Lambda bandwidth item has two sharp constraints the
headline hides — it applies only to functions **outside a VPC**, needs at least
2 GB of memory, and must be switched on per account via Service Quotas
("Network bandwidth per execution environment"). It is not automatic. That is a
strong post on its own, and a close second today.

---

## 4 August 2026 — covered by post #3

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| RFC 9151 / CNSA 1.0 TLS security policies | ALB, NLB | **#3** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-application-network/) |
| Supply chain security added as 10th category (Chainguard, Socket) | Security Hub Extended | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-security-hub-extended-adds-supply-chain-security) |
| Forward Proxy, no-source-preservation mode — **Preview**, us-east-2 only | Network Firewall | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-network-firewall-forward-proxy-preview/) |
| Web Search for GPT models, AWS-operated index, zero data egress | Bedrock | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-bedrock-web/) |
| Spark Connect for interactive sessions | EMR on EC2 | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-emr-ec2-spark-connect/) |
| S3 Vectors in European Sovereign Cloud (Germany) | S3 | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-s3-vectors-european-sovereign-cloud-germany/) |
| Case export to CSV; 15/30-minute interval capacity planning | Connect | skipped | Low-Med | — |
| C8g, I8g regional expansions | EC2 | skipped | Low | — |

**Worth revisiting:** Network Firewall Forward Proxy is the most
architecturally interesting item of the day but is Preview in one Region.
Re-rank it on GA.

---

## 3 August 2026 — covered by post #2

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Provisioned Mode for SQS ESM: 2,000 → 10,000 event pollers | Lambda | **#2** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-Lambda-provisioned-sqs-esm-max-pollers/) |
| Recommended resilience tests, FIS integration, AZ/Regional impairment | Resilience Hub | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-resilience-hub/) |
| Image layers up to 200 GB (Docker push only; `UploadLayerPart` stays 50 GB) | ECR | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-ecr-image-layers/) |
| 1M token context for GPT-5.6 Sol/Terra/Luna | Bedrock | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/gpt-sol-terra-luna-long-context-bedrock) |
| Full fine-tuning in serverless customization, 25+ open models | SageMaker AI | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-sagemaker-fft) |
| Continuous modernization GA — repo-wide tech debt analysis, opens PRs | AWS Transform | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/7/aws-transform-continuous-general-available) |
| 15 new resource types; auto-recorded if recording all types | Config | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-config-new-resource-types) |
| Max account quota visible in Service Quotas — us-east-1 only | Organizations | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-organizations/) |
| Miggo Security managed rule groups for AI/ML apps | WAF | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/07/aws-waf-miggo-managed-rule-groups) |
| I7i in Thailand and Tel Aviv; GameLift Streams stream URLs; SageMaker Unified Studio Teradata connector; Transform Windows offline schema transformation; Context Ontology Accelerator | EC2, GameLift, SageMaker, AWS Transform | skipped | Low | — |

**Worth revisiting:** ECR's 200 GB layers has a sharp asymmetry worth a post —
Docker push reaches 200 GB while the SDK/CLI `UploadLayerPart` path stays at
50 GB. Relevant to anyone packaging model weights into images.

---

## 27–31 July 2026 — covered by post #1

| Item | Service | Status | Importance | Reference |
| --- | --- | --- | --- | --- |
| Policy-Based Routing GA | Transit Gateway | **#1** | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/07/aws-transit-gateway-policy-based-routing/) |
| Managed Prometheus collectors, OTLP format, hourly collector charge | CloudWatch | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/07/cloudwatch-managed-collectors/) |
| Java 8/11/17 on AL2023; AL2 runtimes supported to 30 June 2027 | Lambda | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/07/aws-lambda-java-amazon-linux/) |
| Multi-Region support for the Identity Center directory | IAM Identity Center | open | High | [link](https://aws.amazon.com/about-aws/whats-new/2026/07/aws-iam-identity-center-extends-multi-region-support-to-identity-center-directory) |
| Policy Simulator moves to IAM console, adds SCP and condition-key testing | IAM | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/07/iam-policy-simulator-iam-console/) |
| Multicloud connectivity to OCI GA — us-east-1 only | AWS Interconnect | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/07/aws-announces-AWS-interconnect-multicloud-OCI-GA/) |
| PrivateLink for the cluster OIDC endpoint (IRSA without internet egress) | EKS | open | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/07/amazon-eks-oidc-endpoint-privatelink) |
| BGP route visibility on VIFs, `ListVirtualInterfaceRoutes` | Direct Connect | cited in #1 | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/07/aws-direct-connect-bgp-visibility/) |
| Variant data type for Apache Iceberg V3 | S3 Tables | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/07/amazon-s3-tables-variant-iceberg-v3/) |
| Multi-Region clusters in 4 more Regions (16 total) | Aurora DSQL | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/07/amazon-aurora-dsql-adds-multi-region-clusters-four-more-regions/) |
| MCP App for exposure findings — **Preview** | Security Hub | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/07/aws-security-hub-mcp-app/) |
| Pre-parse and new text transformations | WAF | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/07/aws-waf/) |
| Instance Refresh support in CloudFormation | EC2 Auto Scaling | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/07/ec2-auto-scaling-instance-refresh-cloudformation) |
| Express brokers deliver to S3 and to Iceberg streaming tables | MSK | open | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/07/aws-msk-express-brokers-delivers-to-amazon-s3) |
| Standard to Enterprise Edition upgrade | Managed Microsoft AD | open | Low | [link](https://aws.amazon.com/about-aws/whats-new/2026/07/aws-microsoft-ad-edition-upgrade/) |

**Worth revisiting:** the Lambda Java AL2023 item carries a hard deadline —
AL2-based Java runtimes are supported only to 30 June 2027. Worth writing well
before that date rather than after.

---

## 5 December 2026 - Well-Architected optimization, covered by post #97

Thin news day after re:Invent closed, so the pick came from the held Ops Agent
block rather than from the day's feed. The Well-Architected optimization
integration was covered in passing by #95 as one of seven Ops Agent items; #97
is the dedicated post, written against the Support plans page and the Ops Agent
user guide. The finding that makes it worth its own post is that it is "a service
provided by AWS Support", included at no additional cost with Business+ and
Enterprise - so the gate on it is a support contract rather than an IAM policy,
and it returns IaC changes and SSM runbooks rather than findings.

Weekly Intelligence #18 also published today, covering the 30 November - 4
December news window: 61 announcements, nine dailies (#89-#97) drawn from it.
The What's New feed held exactly 100 items reaching back only to 29 November,
a one-day margin on the window, with no truncation warning.

## 9 December 2026 - S3 Tables table quota, covered by post #99

Picked from the 8 December feed on Jay's instruction. A quota increase is
normally a one-line item; this one earns a post because of what the quota page
shows beside it.

Tables per table bucket went 10,000 to 100,000, free and by default, in every
Region S3 Tables supports. Namespaces per table bucket did not move: still
10,000. The announcement names the design the increase is for - a table per
tenant, application or data source - and a namespace-per-tenant layout now binds
at 10,000 tenants rather than 100,000 tables. The constraint moved rather than
disappeared.

Two smaller readings. The 10 million figure is 100 buckets times 100,000 tables,
two adjustable defaults rather than a ceiling, and reaching it means running the
100 buckets the increase exists to let you avoid. And the benefit the
announcement states almost in passing is the real one: related tables can stay
in one bucket with one set of bucket-level settings, instead of being split
across buckets to satisfy a number. That is governance consolidation, not
capacity.

Worth knowing before a consolidation: PutRows quotas are per table, so density
does not contend, but migration concurrency is 10 per account and 1 per
destination table.

| Item | Service | Status | Importance | Link |
| --- | --- | --- | --- | --- |
| Up to 100,000 tables per table bucket, from 10,000 - free, by default, all Regions | S3 Tables | #99 | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/s3-tables-100k-per-bucket/) |

## 10 December 2026 - AWS Quick voice mode, covered by post #100

Picked from the 9 December feed on Jay's instruction. The announcement is short
and the user guide carries the finding.

Voice mode is announced for the moments when typing is not practical - between
meetings, away from your desk - and the announcement itself says that an action
needing approval, such as sending an email, is approved on screen. The user
guide explains why: Quick shows an approval card you choose to allow or deny,
and spoken approvals are not available in the preview. The verbs on the card are
send, publish, change, so every side effect needs a hand and a glance. Reading,
asking and drafting are hands-free; committing anything is not. That is the
conservative order to ship in rather than a gap, but it is the expectation most
likely to be wrong.

The reassuring detail is the one least likely to be noticed: it uses the same
connected sources, permissions and agents as chat, so there is no new access to
review. Multi-step work is dispatched rather than held in the conversation. Two
Regions, a 15-minute idle session timeout, an administrator off switch, and a
separate dictation icon sitting beside it in the same input.

Neither source states a charge for voice mode, so the cost is unstated rather
than zero.

| Item | Service | Status | Importance | Link |
| --- | --- | --- | --- | --- |
| Voice mode preview - spoken conversation about calendar, email and messages; approvals stay on screen | Quick | #100 | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-quick-talk-preview/) |

## 11 December 2026 - AWS Advanced Rust Driver Wrapper GA, covered by post #101

Picked from the 10 December feed on Jay's instruction.

The announcement claims it reduces RDS Blue/Green switchover, Aurora Global
database switchover and database failover times, and the mechanism is one clause:
it is natively integrated with Aurora and RDS, so it monitors cluster status and
connects to newly promoted writers. The driver learns the new writer from the
cluster rather than from a name lookup.

The announcement never states the problem that makes this worth anything, so the
post uses the sibling Python wrapper's blog, where AWS documents it: the writer
endpoint is repointed by updating the instance endpoint in DNS, and inherent
propagation delays can take up to 30 seconds to resolve. That driver publishes
7 seconds or less with topology awareness. The Rust announcement publishes no
figure and I found none, so the post is explicit that 7 seconds is the Python
driver's number and does not transfer.

Adoption is cheap because it is a wrapper over tokio-postgres and SQLx that
preserves the community API, with optional deadpool pooling, Apache 2.0. What it
adds besides capability is AWS code in the connection path and a driver making
its own calls to learn cluster state - traffic and permissions the announcement
does not quantify.

| Item | Service | Status | Importance | Link |
| --- | --- | --- | --- | --- |
| Advanced Rust Driver Wrapper GA - faster switchover and failover, Secrets Manager and IAM auth, Apache 2.0 | RDS, Aurora | #101 | Medium | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-rust-driver-wrapper-ga/) |

## 12 December 2026 - RDS cross-Region backups on additional volumes, covered by post #102

Picked from the 11 December feed on Jay's instruction. Weekly Intelligence #19
also published today, covering the 7-11 December window: 56 announcements, five
dailies (#98-#102) drawn from it, one per day. Feed audit clean - all 19 sources
alive, What's New reaching back to 1 December against a window starting the 7th.

The announcement closes a real gap: additional storage volumes, which take an
instance to 256 TiB, previously disqualified it from cross-Region automated
backups, so the databases most needing DR were the ones that could not have it.

Three constraints come from the user guide rather than the announcement, and the
first is the finding. "All commercial AWS Regions ... where cross-Region
automated backup is supported" sounds like breadth; the pairing matrix shows many
source Regions with exactly one destination - Milan to Frankfurt, UAE to
Frankfurt, Tel Aviv to Ireland, Calgary to Canada Central. Availability means the
feature exists, not that you choose where the copy lands. Second, snapshot copy
charges apply to the transfer and standard storage charges apply at the
destination, which at 256 TiB is the deciding number and is absent from the
announcement. Third, it is unsupported on Multi-AZ DB clusters while supported on
Multi-AZ DB instance deployments - one word apart.

| Item | Service | Status | Importance | Link |
| --- | --- | --- | --- | --- |
| Cross-Region automated backups for instances on additional storage volumes, up to 256 TiB | RDS SQL Server, RDS Oracle | #102 | Med-High | [link](https://aws.amazon.com/about-aws/whats-new/2026/12/amazon-rds-additional-storage-volumes-cross-region-automated-backup/) |

## Standing candidates

Items held here deliberately, independent of the daily cycle. Useful when a
day produces no significant news.

- **Network Firewall Forward Proxy** — write on GA and wider Region support.
- **CloudWatch managed Prometheus collectors** — strong operations topic,
  competes well any day it is not beaten by something GA and free.
- **Lambda Java on AL2023** — deadline-driven, 30 June 2027.
- **EKS PrivateLink for OIDC** — closes a well-known private-cluster gap.
