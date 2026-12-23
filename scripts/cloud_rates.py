"""Public US Linux retail snapshots. Reject missing or ambiguous rates."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import urlopen
from pathlib import Path
from bs4 import BeautifulSoup
import json
import re
import math


def read(url):
    with urlopen(url, timeout=90) as response:
        return response.read()


def azure(query):
    url = 'https://prices.azure.com/api/retail/prices?' + urlencode({
        '$filter': "armRegionName eq 'eastus' and " + query})
    page = json.loads(read(url))
    if page.get('NextPageLink'):
        raise ValueError('Unexpected additional rates')
    return [row for row in page['Items'] if row['currencyCode']=='USD' and row['armRegionName']=='eastus']


def one(rows):
    value, = set(row['retailPrice'] for row in rows)
    return value


def vm(n):
    name = f'D{n}s v5'
    rows = azure(f"armSkuName eq 'Standard_D{n}s_v5' and serviceName eq 'Virtual Machines'")
    def rate(suffix='',term=None):
        return one(r for r in rows if r['productName']=='Virtual Machines Dsv5 Series'
                   and r['meterName']==name+suffix and r.get('reservationTerm')==term
                   and r['type']==('Reservation' if term else 'Consumption') and r['unitOfMeasure']=='1 Hour')
    return [rate(),rate(' Spot'),rate(term='1 Year')/8760,rate(term='3 Years')/26280]


def disks():
    rows = azure("productName eq 'Standard SSD Managed Disks'")
    return {size:one(r for r in rows if r['meterName']==f'E{tier} LRS Disk'
                     and r['type']=='Consumption' and r['unitOfMeasure']=='1/Month')
            for size,tier in [(32,4),(64,6),(128,10),(256,15),(512,20),(1024,30)]}


def google(path):
    soup = BeautifulSoup(read('https://cloud.google.com/'+path), 'html.parser')
    result = {}
    for row in soup.select('tr'):
        text = ' '.join(row.stripped_strings)
        if text.startswith(('n2-standard-2 ','n2-standard-4 ','n2-standard-8 ','Balanced provisioned space ')):
            table = row.find_parent('table')
            if not table.find_previous(string='Iowa (us-central1)'):
                raise ValueError('Check GCP region')
            if 'general-purpose' in path and text.startswith('n2-') and 'Compute Resource CUDs - 1 Year' not in table.text:
                raise ValueError('Check CUD columns')
            if ('gibibyte hour' if 'Balanced' in text else '1 hour') not in text:
                raise ValueError(text)
            result[text.split()[0]] = list(map(float,re.findall(r'\$([0-9.]+)',text)))
    return result


with ThreadPoolExecutor(5) as pool:
    base,spot = [pool.submit(google,path) for path in ('products/compute/pricing/general-purpose','spot-vms/pricing')]
    storage = pool.submit(disks)
    sizes = (2,4,8)
    az = dict(zip(sizes,pool.map(vm,sizes)))
    gcp = {}
    for n in sizes:
        key = f'n2-standard-{n}'
        regular,_,_,year,three = base.result()[key]
        short, = spot.result()[key]
        gcp[n] = [regular,short,year,three]
    disk, = base.result()['Balanced']
    data = dict(Azure=az,GCP=gcp,managed=storage.result(),balanced=disk)
for rate in [disk,*data['managed'].values(),*(v for cloud in (az,gcp) for row in cloud.values() for v in row)]:
    if not math.isfinite(rate) or not 0 < rate < 500:
        raise ValueError(rate)
for cloud in (az,gcp):
    for regular,short,year,three in cloud.values():
        if not three < year < regular < 5 or short > 5:
            raise ValueError(cloud)
data['checked'] = datetime.now(timezone.utc).isoformat()
Path('data/cloud-rates.json').write_text(json.dumps(data,indent=2)+'\n')
