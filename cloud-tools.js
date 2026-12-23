(() => {
  const $ = id => document.getElementById(id);
  const root = $('extra-tools');
  const buttons = [...$('provider-tools').children];
  const price = n => '$'+n.toFixed(2);
  let cloud, azure, rates, mode=0;
  const list = values => values.map(v=>'<option>'+v+'</option>').join('');
  const field = (label,id,value,min,max) => `<label>${label}<input class="cidr-input" id="${id}" type="number" min="${min}" max="${max}" required value="${value}"></label>`;
  const region = {AWS:'N. Virginia',Azure:'East US',GCP:'Iowa'};
  const model = n => ({AWS:'m5.'+({2:'large',4:'xlarge',8:'2xlarge'})[n],Azure:'D'+n+'s v5',GCP:'n2-standard-'+n});
  function calculate() {
    const out=$('quote');
    if (!out || !rates) return;
    if (root.querySelector(':invalid')) {
      out.textContent='Choose 1–744 hours and 10–1,024 GiB of storage.';
      return;
    }
    const n=parseInt($('cores').value), hours=+$('hours').value, size=+$('disk').value;
    const tier=Object.keys(rates.managed).map(Number).find(x=>x>=size);
    const costs={Azure:rates.managed[tier],GCP:rates.balanced*730*size,AWS:EBS_PRICES['us-east-1'].gp3.gb*size};
    const disks={Azure:'Standard SSD LRS · '+tier+' GiB tier',GCP:'Balanced PD · '+size+' GiB',AWS:'gp3 · '+size+' GiB'};
    const providers=cloud==='Compare'?['AWS','Azure','GCP']:[cloud];
    out.innerHTML='<div class="cards">'+providers.map(c=>{
      const type=model(n)[c], disk=costs[c];
      const [hourly,spot,one,three]=c==='AWS'?[AWS_PRICES['us-east-1'][type].Linux]:rates[c][n];
      return `<div class="panel-card"><b>${c} · ${region[c]}</b><br>${type}<br>
        <strong>${price(hourly*hours+disk)}</strong> / month<br>
        Compute ${price(hourly*hours)} · Disk ${price(disk)}<br><small>${disks[c]}</small>
        ${providers.length===1?`<hr>Spot · ${price(spot*hours+disk)}<br>
        ${azure?'Reservation':'Resource CUD'} · 1 year ${price(one*730+disk)}<br>
        ${azure?'Reservation':'Resource CUD'} · 3 years ${price(three*730+disk)}`:''}</div>`;
    }).join('')+'</div>';
    const stamp= s=>s.slice(0,16).replace('T',' ')+' UTC'+(Date.now()-Date.parse(s)>8*3600000?' · Update overdue':'');
    out.innerHTML+=`<small>USD · Linux on demand · 730 hours of disk storage. Excludes transactions, networking, taxes and automatic discounts. ${cloud==='Compare'?'Matched CPU and memory only. Regions, performance and disk tiers differ. AWS checked '+AWS_PRICE_DATE+'.':'Spot capacity can be interrupted. Commitments assume 730 billed hours per month even for lower usage.'}<br>Azure and GCP checked ${stamp(rates.checked)} · <a href="https://azure.microsoft.com/pricing/details/virtual-machines/linux/">Azure</a> · <a href="https://cloud.google.com/products/compute/pricing/general-purpose">Google Cloud</a></small>`;
  }
  function estimate(box) {
    box.innerHTML=`<div class="cards"><label>Linux · vCPU / RAM<select id="cores" class="ec2-select">${list(['2 / 8 GiB','4 / 16 GiB','8 / 32 GiB'])}</select></label>
      ${field('Hours per month','hours',730,1,744)}${field('Disk size (GiB)','disk',100,10,1024)}</div>
      <div id="quote" aria-live="polite">Loading public prices…</div>`;
    $('cores').selectedIndex=1;
    box.oninput=calculate;
    if (rates) return calculate();
    fetch('/data/cloud-rates.json',{cache:'no-store'}).then(r=>r.json()).then(d=>{rates=d;calculate()})
      .catch(()=>{if ($('quote')) $('quote').textContent='Prices unavailable. Try again later.'});
  }
  function subnet(box) {
    box.innerHTML='<label>IPv4 subnet<input class="cidr-input" id="block" value="10.0.0.0/24"></label><label>Equal subnets<select class="ec2-select" id="parts">'+list([1,2,4,8])+'</select></label><div id="ranges" aria-live="polite"></div>';
    const ip=v=>[24,16,8,0].map(b=>(v>>>b)&255).join('.');
    box.oninput=()=>{
      const m=$('block').value.trim().match(/^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})\/(\d{1,2})$/);
      const k=+$('parts').value, prefix=m?+m[5]+Math.log2(k):99;
      if (!m || m.slice(1,5).some(x=>+x>255) || +m[5]< (azure?2:4) || prefix>29)
        return $('ranges').textContent='Check the IPv4 block. Each subnet must be /'+(azure?2:4)+' through /29.';
      const count=2**(32-prefix), base=Math.floor(m.slice(1,5).reduce((a,b)=>256*a+Number(b),0)/(count*k))*count*k;
      $('ranges').innerHTML=(azure?'Azure reserves the first four addresses and the last address.':'Google Cloud primary ranges reserve the first two and last two addresses.')+
        '<br>'+ (count-(azure?5:4)).toLocaleString()+' usable addresses per subnet.'+
        Array.from({length:k},(_,i)=>base+i*count).map(a=>'<p><b>'+ip(a)+'/'+prefix+'</b> · '+ip(a+(azure?4:2))+' – '+ip(a+count-(azure?2:3))+'</p>').join('');
    };
    box.oninput();
  }
  function snippets(box) {
    box.innerHTML='<label>Terraform · '+(azure?'AzureRM':'Google')+'<select class="ec2-select" id="sample">'+list(['Network and subnet','Disk'])+'</select></label><pre></pre><button class="tools-tab">Copy</button> <small>Configure your provider first. Creating resources can incur costs.</small>';
    const pre=box.querySelector('pre'), copy=box.querySelector('button');
    copy.className="ec2-select";
    let seq=0;
    $('sample').onchange=async()=>{
      const token=++seq;
      copy.disabled=true;
      copy.textContent='Copy';
      try {
        const res=await fetch('/data/cloud-tf/'+cloud.toLowerCase()+'-'+($('sample').selectedIndex?'disk':'network')+'.tf');
        if(!res.ok) throw Error();
        const src=await res.text();
        if(token!==seq) return;
        pre.textContent=src;
        copy.disabled=false;
      } catch {if(token===seq) pre.textContent='Snippet unavailable.'}
    };
    copy.onclick=async()=>{
      try {await navigator.clipboard.writeText(pre.textContent);copy.textContent='Copied'}
      catch {copy.textContent='Select the code to copy manually'}
    };
    $('sample').onchange();
  }
  function policy(box) {
    box.innerHTML='<label>'+ (azure?'Azure custom role':'GCP allow policy')+' JSON<textarea class="cidr-input" rows="8" id="policy"></textarea></label><button class="ec2-select">Analyze locally</button><p aria-live="polite"></p><small>Basic warnings only. Conditions, inheritance and effective permissions require a separate review. Your policy stays in this browser.</small>';
    $('policy').placeholder=azure?'{"permissions":[{"actions":["*"]}]}':'{"bindings":[{"role":"roles/editor","members":["allUsers"]}]}';
    box.querySelector('button').onclick=()=>{
      const result=box.querySelector('p'), flags=new Set();
      try {
        const data=JSON.parse($('policy').value);
        if(azure){
          const role=data.properties||data;
          const entries=role.permissions||role.Permissions||[role];
          if(!Array.isArray(entries)||!entries.length) throw Error();
          for(const entry of entries){
            const actions=[entry.actions,entry.Actions,entry.dataActions,entry.DataActions].filter(Boolean);
            if(!actions.length || actions.some(a=>!Array.isArray(a))) throw Error();
            for(const a of actions.flat()){
              if(typeof a!=='string') throw Error();
              if(a.includes('*')) flags.add('Wildcard permission. Limit actions to those required.');
              if(/roleAssignments\/write|roleDefinitions\/write/i.test(a)) flags.add('Can modify Azure access. Review delegation.');
            }
          }
          if((role.assignableScopes||role.AssignableScopes||[]).some(s=>/^\/subscriptions\/[^/]+\/?$/i.test(s)||s==='/')) flags.add('Broad assignable scope. Check role assignments.');
        } else {
          if(!Array.isArray(data.bindings)||!data.bindings.length) throw Error();
          for(const b of data.bindings){
            if(typeof b.role!=='string'||!Array.isArray(b.members)||b.members.some(x=>typeof x!=='string')) throw Error();
            if(b.members.some(m=>['allUsers','allAuthenticatedUsers'].includes(m))) flags.add('Public or broadly authenticated access.');
            if(/^roles\/(owner|editor|viewer)$/.test(b.role)) flags.add('Basic role. Consider a narrower predefined role.');
            if(/serviceAccount(TokenCreator|User)|IamAdmin/i.test(b.role)) flags.add('Review impersonation or IAM administration rights.');
          }
        }
        result.textContent=[...flags].join(' ')||'No matching warnings. This does not establish that access is safe.';
      } catch {result.textContent='Check the JSON and use the format shown in the example.'}
    };
  }
  function render(){
    $('aws-original').hidden=cloud!=='AWS';
    root.hidden=cloud==='AWS';
    buttons.forEach(b=>b.setAttribute('aria-pressed',String(b.textContent===cloud)));
    root.replaceChildren();
    if(root.hidden) return;
    if(cloud!=='Compare'){
      const nav=document.createElement('div');
      nav.className='tools-tabs';
      [azure?'VM Cost Estimator':'Compute Engine Cost',azure?'VNet Subnets':'VPC Subnets','Terraform Snippets',azure?'RBAC Analyzer':'IAM Analyzer'].forEach((name,i)=>{
        const b=document.createElement('button');
        b.textContent=name;
        b.className='tools-tab'+(mode===i?' active':'');
        b.setAttribute('aria-pressed',String(mode===i));
        b.onclick=()=>{mode=i;render();root.querySelectorAll('button')[i].focus({preventScroll:true})};
        nav.append(b);
      });
      root.append(nav);
    }
    const box=document.createElement('div');
    root.append(box);
    [estimate,subnet,snippets,policy][mode](box);
  }
  buttons.forEach(b=>b.onclick=()=>{cloud=b.textContent;azure=cloud==='Azure';mode=0;render()});
})();
