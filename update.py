import json, datetime as dt, urllib.request, xml.etree.ElementTree as ET, email.utils, pathlib, concurrent.futures
ROOT=pathlib.Path(__file__).parent; OUT=ROOT/'data.json'
try: data=json.loads(OUT.read_text())
except (OSError,ValueError): data={'events':[],'races':[],'drivers':[],'constructors':[],'news':[],'states':{}}
now=dt.datetime.now(dt.timezone.utc); taipei=now.astimezone(dt.timezone(dt.timedelta(hours=8))); year=taipei.year; target=year+1 if taipei.month==12 else year
stamp=taipei.isoformat(timespec='minutes'); states=data.setdefault('states',{})
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':'PokePitPersonal/1.0 (personal fan dashboard)'})
    with urllib.request.urlopen(req,timeout=25) as r: return r.read()
def j(url): return json.loads(get(url))
base='https://api.jolpi.ca/ergast/f1/'
def races():
    a=j(f'{base}{target}/races/?limit=100')['MRData']['RaceTable']['Races']; return a
def standings(kind):
    a=j(f'{base}{year}/{kind}standings/')['MRData']['StandingsTable']['StandingsLists']; return a[0] if a else None
def feed(url,source,kind):
    root=ET.fromstring(get(url)); result=[]
    for item in root.findall('.//item')[:35]:
        title=item.findtext('title'); link=item.findtext('link'); date=item.findtext('pubDate')
        if not title or not link or not date: continue
        try: date=email.utils.parsedate_to_datetime(date).isoformat()
        except (ValueError,TypeError): continue
        result.append({'title':title,'link':link,'date':date,'source':source,'kind':kind})
    return result
feeds=[('https://www.formula1.com/content/fom-website/en/latest/all.xml','Formula 1','F1'),('https://www.motorsport.com/rss/f1/news/','Motorsport.com','F1'),('https://news.google.com/rss/search?q=site%3Apokemongo.com%2Fnews&hl=zh-TW&gl=TW&ceid=TW%3Azh-Hant','Google News · Pokémon GO 官方網站索引','Pokémon GO')]
tasks={'events':lambda:j('https://raw.githubusercontent.com/bigfoott/ScrapedDuck/data/events.json'),'races':races,'drivers':lambda:standings('driver'),'constructors':lambda:standings('constructor')}
for i,(u,s,k) in enumerate(feeds): tasks[f'news{i}']=lambda u=u,s=s,k=k:feed(u,s,k)
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
    futures={k:pool.submit(fn) for k,fn in tasks.items()}
    for k,f in futures.items():
        try:
            value=f.result()
            if not value: raise ValueError('empty data')
            if k.startswith('news'):
                source=feeds[int(k[-1])][1]; data['news']=[x for x in data['news'] if x['source']!=source]+value
            elif k in ('drivers','constructors'):
                data[k]=value['DriverStandings' if k=='drivers' else 'ConstructorStandings']; data['standingsSeason']=value['season']
            else: data[k]=value
            states[k]='已同步 '+stamp
        except Exception as exc:
            print(k,type(exc).__name__,str(exc)[:200]); states[k]=states.get(k,'無資料').split('；')[0]+'；本次更新失敗，保留既有資料'
data['news']=sorted(data['news'],key=lambda x:x['date'],reverse=True)[:100]
data['stamp']=stamp+'（背景檢查時間，個別來源狀態見首頁）'; OUT.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
