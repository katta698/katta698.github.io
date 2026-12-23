"""Refresh the portfolio's public AWS catalogues without AWS credentials."""
import concurrent.futures
import csv
import datetime as dt
import email.utils
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.request

OUT = Path('data/portfolio-prices.json')
HOST = 'https://pricing.us-east-1.amazonaws.com'
NOW = dt.datetime.now(dt.timezone.utc)
NAMES = ['AWS_PRICES', 'EBS_PRICES', 'RI_PRICES', 'SP_PRICES', 'SPOT_PRICES']


def download(url, output, pattern, context=()):
    # Filter the multi-hundred-MB bulk files while streaming. Require both
    # processes to succeed so partial responses cannot replace a good table.
    with output.open('wb') as f, subprocess.Popen(
        ['curl', '-fsSL', '--max-time', '450', url], stdout=subprocess.PIPE
    ) as proc:
        subprocess.run(['grep', *context, '-E', pattern], stdin=proc.stdout,
                       stdout=f, check=True, env=dict(os.environ, LC_ALL='C'))
        if proc.wait():
            raise ValueError('Incomplete download: ' + url)


def regional(region, types, directory, sp_url):
    bulk = directory / (region + '.csv')
    plans = directory / (region + '.sp')
    pattern = '|'.join(re.escape(t) for t in types)
    download(f'{HOST}/offers/v1.0/aws/AmazonEC2/current/{region}/index.csv',
             bulk, f'^"SKU"|,"({pattern}|standard)",|EBS:Volume')
    download(HOST + sp_url, plans,
             f'1 year No Upfront Compute Savings Plan|BoxUsage:({pattern})"', ('-B1','-A10'))
    ec2, ebs, reserved, savings, skus = {}, {}, {}, {}, {}
    with bulk.open() as file:
        for d in csv.DictReader(file):
            if d['Region Code'] != region or d['Currency'] != 'USD':
                continue
            t, v = d['Instance Type'], d['Volume API Name']

            if t not in types and not v:
                continue
            price = float(d['PricePerUnit'] or 0)
            if price <= 0:
                continue
            if v and d['TermType']=='OnDemand':
                usage = d['usageType']
                if v in ('gp3a','io2a'):
                    field = {'GB-Mo':'gb','GB-month':'gb','IOPS-Mo':'iops','GiBps-mo':'throughput'}[d['Unit']]
                    if '.tier' in usage:
                        field += usage.split('.tier')[-1]
                    ebs.setdefault(v,{})[field] = price
                    continue
                if 'VolumeConsumedUsage' in usage or 'VolumeUsage.' in usage and v not in ('gp3','gp2','io1','io2','sc1','st1','standard'):
                    print('::warning::Review new AWS storage type '+v+' '+usage)
                if 'MULTI_AZ' in usage or '.tier' in usage:
                    continue
                field = {'GB-Mo':'gb', 'GB-month':'gb', 'IOPS-Mo':'iops',
                         'GiBps-mo':'throughput'}.get(d['Unit'])
                if field and v in ('gp3','gp2','io1','io2','st1','sc1','standard'):
                    ebs.setdefault(v,{})[field] = price
                continue
            system = d['Operating System']
            if (t not in types or system not in types[t] or d['Tenancy']!='Shared'
                    or d['CapacityStatus']!='Used' or d['Pre Installed S/W']!='NA'
                    or d['License Model']!='No License required'
                    or d['Product Family']!='Compute Instance'
                    or not d['usageType'].endswith('BoxUsage:'+t)):
                continue
            if d['TermType']=='OnDemand' and d['Unit']=='Hrs':
                ec2.setdefault(t,{})[system] = price
                if system=='Linux':
                    skus[d['SKU']] = t
            elif d['OfferingClass']=='standard' and system in ('Linux','Windows'):
                years = int(d['LeaseContractLength'][0])
                term = (years,d['PurchaseOption'],d['Unit'])
                key = {(1,'No Upfront','Hrs'):'ri1yNoUp',(1,'All Upfront','Quantity'):'ri1yAllUp',
                       (3,'All Upfront','Quantity'):'ri3yAllUp'}.get(term)
                if key:
                    value = price if term[2]=='Hrs' else price/(years*8760)
                    reserved.setdefault(t,{}).setdefault(system,{})[key] = round(value,6)
    content = plans.read_text()
    plan = re.search(r'"sku"\s*:\s*"(\w+)",\s*"description"\s*:\s*"1 year No Upfront Compute Savings Plan"',content)[1]
    for sku, price in re.findall(r'"rateCode"\s*:\s*"'+plan+r'\.(\w+)"[^}]*?"price"\s*:\s*"([.\d]+)"',content):
        if sku in skus:
            savings[skus[sku]] = float(price)
    return ec2, ebs, reserved, savings


def spot(types):
    with urllib.request.urlopen('https://spot-price.s3.amazonaws.com/spot.json',timeout=45) as response:
        stamp = email.utils.parsedate_to_datetime(response.headers['Last-Modified'])
        if not dt.timedelta(minutes=-10) < NOW-stamp < dt.timedelta(hours=8):
            raise ValueError('Stale Spot source')
        regions = json.load(response)['config']['regions']
    result = {}
    for entry in regions:
        r = entry['region']
        if r not in types:
            continue
        for family in entry['instanceTypes']:
            for size in family['sizes']:
                t = size['size']
                if t not in types[r]:
                    continue
                for col in size['valueColumns']:
                    if col['name']=='linux':
                        result.setdefault(r,{})[t] = dict(usd=float(col['prices']['USD']),at=stamp.isoformat())
    return result


def validate(old,new,path=''):
    if isinstance(old,dict):
        if set(old)!=set(new):
            raise ValueError(f'{path} missing {set(old)-set(new)} extra {set(new)-set(old)}')
        for k,v in old.items():
            validate(v,new[k],path+'/'+k)
    elif not isinstance(old,str) and not (math.isfinite(new) and 0 < new < 100000):
        raise ValueError(path)


def refresh(data,folder,daily):
    types = data['AWS_PRICES']
    if daily:
        urls = {}
        with urllib.request.urlopen(HOST+'/savingsPlan/v1.0/aws/AWSComputeSavingsPlan/current/region_index.json',timeout=45) as f:
            urls = {x['regionCode']:x['versionUrl'] for x in json.load(f)['regions']}
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            tasks = {r:pool.submit(regional,r,t,folder,urls[r])
                     for r,t in types.items()}
            for r,job in tasks.items():
                for name,table in zip(NAMES,job.result()):
                    if name=='EBS_PRICES':
                        for vol,fields in [('gp3a','gb gb2 iops throughput'),('io2a','gb gb2 iops iops2 iops3')]:
                            if vol in table:
                                data[name][r].setdefault(vol,dict.fromkeys(fields.split(),1))
                    validate(data[name][r],table,name+'/'+r)
                    data[name][r] = table
        data['checked'] = NOW.isoformat()
    rates = spot(types)
    validate(data['SPOT_PRICES'], rates,'spot')
    data['SPOT_PRICES'] = rates
    data['spotChecked'] = NOW.isoformat()
    OUT.write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:
        refresh(json.loads(OUT.read_text()), Path(folder), '--daily' in sys.argv)
