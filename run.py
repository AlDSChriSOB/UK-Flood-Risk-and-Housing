"""Compare district-level residential surface-water exposure and HPI area prices."""
import argparse,csv,io,math,re,statistics,zipfile
from pathlib import Path
from common import raw,read_csv,csvout,receipt,panel,dump,finite
BASE=Path(__file__).resolve().parent
EA='https://www.data.gov.uk/dataset/0fbb9fcc-8259-43e1-b89f-fd4bb0dd9261/risk-of-flooding-from-surface-water-key-summary-information'
HPI='https://www.gov.uk/government/statistical-data-sets/uk-house-price-index-data-downloads-september-2026'
ONS='https://www.data.gov.uk/dataset/b2c91962-58e7-40f1-ad56-7aa2473a93fd/local-authority-districts-april-2025-names-and-codes-in-the-uk-v2'
U1='https://environment.data.gov.uk/api/file/download?fileDataSetId=b15bdd08-6e4b-4f12-9429-6c07f50e2698&fileName=RoFSW_KeySummaryInfo.zip'
U2='https://publicdata.landregistry.gov.uk/market-trend-data/house-price-index-data/Average-prices-2026-09.csv'
ALIAS={'Bristol, City of':'City of Bristol','Derby':'City of Derby','Herefordshire, County of':'Herefordshire','Kingston upon Hull, City of':'City of Kingston upon Hull','North Gloucestershire':'Tewkesbury','Nottingham':'City of Nottingham','Peterborough':'City of Peterborough','Plymouth':'City of Plymouth','Westminster':'City of Westminster','Bournemouth, Christchurch and Poole':'Bournemouth Christchurch and Poole','St. Helens':'St Helens'}
CODE=re.compile(r'E0[6789]\d{6}$')

def ea_extract(data):
    import openpyxl
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        name=next(n for n in z.namelist() if re.search(r'/RoFSW_PropertiesAtRisk_v202611\.xlsx$',n))
        w=openpyxl.load_workbook(io.BytesIO(z.read(name)),read_only=True,data_only=True)
        worksheet=list(w['Local Authority'].values)
    def section(title):
        i=next(i for i,r in enumerate(worksheet) if r[0]==title)
        if not [str(worksheet[i+3][k]).startswith('Residential') for k in (1,4,7)]==[True]*3:raise ValueError('Residential columns changed')
        out={}
        for r in worksheet[i+4:]:
            n=r[0]
            if n=='TOTAL':break
            if not n or n in out:raise ValueError('EA name key not unique')
            out[n]=[finite(r[k]) for k in (1,4,7)]
        if len(out)<290:raise ValueError('Insufficient EA district coverage')
        return out
    prefix='PROPERTIES AT RISK BY LOCAL AUTHORITY - BREAKDOWN BY PROPERTY TYPE'
    count=section(prefix); pc=section('PERCENTAGE OF '+prefix+' (RELATIVE TO PROPERTY TYPE)')
    if count.keys()!=pc.keys():raise ValueError('EA count and percentage areas differ')
    return {n:count[n]+pc[n] for n in count}

def hpi_extract(data):
    observed={}
    names={}
    for r in read_csv(data):
        c=r['Area_Code']; date=r['Date']
        if not CODE.fullmatch(c) or not '2025-10-01'<=date<='2026-09-01' or not r['Average_Price']:continue
        n=r['Region_Name'].strip()
        if c in names and n!=names[c]:raise ValueError('HPI names changed mid-window')
        names[c]=n
        d=observed.setdefault(c,{})
        if date in d:raise ValueError('Duplicate HPI code-date')
        d[date]=finite(r['Average_Price'])
    if len(set(names.values()))!=len(names):raise ValueError('HPI names not unique')
    return {names[c]:(c,d.get('2026-09-01'),statistics.mean(d.values()) if len(d)==12 else None,len(d)) for c,d in observed.items()}

def extract(f,h):
    ea=ea_extract(f); hp=hpi_extract(h)
    match=set()
    rows=[]
    for e,v in ea.items():
        n=ALIAS.get(e,e); z=hp.get(n,('',None,None,0))
        if z[0]:
            if n in match:raise ValueError('Duplicate name join')
            match.add(n)
        rows.append(dict(area=n,ea_area=e,code=z[0],high_count=int(v[0]),medium_count=int(v[1]),low_count=int(v[2]),
                         high_pct=v[3],medium_pct=v[4],low_pct=v[5],september_price=z[1],avg_12m_price=round(z[2],2) if z[2] else None,price_months=z[3]))
    return rows,sorted(set(hp)-match)

def rank(a):
    pos=sorted(range(len(a)),key=a.__getitem__); ranks=[0.]*len(a); start=0
    while start<len(a):
        end=start+1
        while end<len(a) and a[pos[end]]==a[pos[start]]:end+=1
        for p in pos[start:end]:ranks[p]=(start+1+end)/2
        start=end
    return ranks

def spearman(a,b):
    return round(statistics.correlation(rank(a),rank(b)),4)

def analyse(src):
    out=[];codes=set();names=set()
    for r in src:
        if not r['area'] or r['area'] in names or (r['code'] and (r['code'] in codes or not CODE.fullmatch(r['code']))):raise ValueError('Bad geography key')
        names.add(r['area'])
        if r['code']:codes.add(r['code'])
        values={k:finite(r[k]) for k in ['high_pct','medium_pct','low_pct','high_count','medium_count','low_count']}
        if any(v<0 for v in values.values()) or sum(values[k] for k in ('high_pct','medium_pct','low_pct'))>100.001:raise ValueError('Invalid exposure')
        for k in ('september_price','avg_12m_price'):
            values[k]=finite(r[k]) if r[k] else None
            if values[k] is not None and values[k]<=0:raise ValueError('Invalid price')
        out.append({**r,**values,'any_risk_pct':round(sum(values[k] for k in ('high_pct','medium_pct','low_pct')),3)})
    active=[r for r in out if r['code'] and r['september_price'] and r['avg_12m_price']]
    if len(active)<285:raise ValueError('Insufficient matches for district analysis')
    reg=lambda rows,key,res:spearman([r[key] for r in rows],[r[res] for r in rows])
    nl=[r for r in active if not r['code'].startswith('E09')]
    stats=dict(flood_areas=len(out),matched_full=len(active),unmatched_ea=[r['ea_area'] for r in out if not r['code']],
               missing_full_12m=[r['area'] for r in out if r['code'] and not r['avg_12m_price']],
               spearman_high_vs_september=reg(active,'high_pct','september_price'),spearman_high_vs_12m=reg(active,'high_pct','avg_12m_price'),
               spearman_high_vs_12m_excluding_london=reg(nl,'high_pct','avg_12m_price'),spearman_any_vs_12m=reg(active,'any_risk_pct','avg_12m_price'))
    return sorted(out,key=lambda r:(-r['high_pct'],r['area'])),stats

def build():
    out,s=analyse(list(read_csv((BASE/'source.csv').read_bytes())))
    s['hpi_only']=(BASE/'hpi_only.txt').read_text().splitlines()
    csvout(BASE/'data.csv',out);dump(BASE,s)
    brief=[{**r,'pounds':f"£{r['september_price']:,.0f}" if r['september_price'] else None,'avg':f"£{r['avg_12m_price']:,.0f}" if r['avg_12m_price'] else None,'pct':f"{r['high_pct']:.2f}%",'any':f"{r['any_risk_pct']:.2f}%"} for r in out]
    panel(BASE,'England surface-water flood exposure and area property values','District-level co-exposure only: modelled flood likelihood for residential properties versus the market-wide local house price index.',
        [('Districts with fully matched data',s['matched_full']),('High-risk share vs 12-month HPI rank',s['spearman_high_vs_12m']),('Same association excluding London',s['spearman_high_vs_12m_excluding_london'])],brief,
        [('area','Local authority'),('pct','High risk (residential %)'),('any','Any published risk (residential %)'),('high_count','High-risk residential count'),('pounds','Sep 2026 UK HPI average price'),('avg','Mean monthly price (Oct 2025–Sep 2026)')],
        ['EA November 2026 RoFSW release uses the National Receptor Dataset 2023 property inventory; high likelihood means at least 3.3% annual chance. These are modelled exposure estimates, not realized losses.',
         'Joined by vetted exact district labels and explicit aliases; no addresses, people, insurance data or private information.',
         'Spearman rank measures descriptive area-level association; differences in housing mix, geography and property composition can confound it. Local HPI is provisional and revisable; the trailing mean is descriptive, not a transaction-weighted sale price.',
         'The joined tables cannot estimate a price discount for a flood-exposed home. A credible claim would need a spatially matched, privacy-controlled transaction design with controls and identification checks.'], [('Environment Agency',EA),('HM Land Registry UK HPI',HPI),('ONS code/alias reference',ONS)])
    print(s)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--refresh',action='store_true');p.add_argument('--flood');p.add_argument('--hpi');a=p.parse_args()
    if a.refresh:
        f,h=raw(a.flood,U1),raw(a.hpi,U2); rows,miss=extract(f,h)
        csvout(BASE/'source.csv',rows);(BASE/'hpi_only.txt').write_text(''.join(n+'\n' for n in miss));receipt(BASE,[(U1,f),(U2,h)],'EA November 2026 local authority district residential exposure counts and shares; monthly HPI aggregates October 2025–September 2026. Explicit name alias lookup, including ONS-confirmed E07000083.')
    build()
