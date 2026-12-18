import re, html, csv, io, urllib.parse, time, json, datetime as dt, urllib.request, xml.etree.ElementTree as ET, email.utils, pathlib, concurrent.futures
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
def clean_text(value):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]*>', ' ', str(value or '')))).strip()
def excerpt(value,title):
    text=clean_text(value)
    if not text or text==clean_text(title): return ''
    # Short excerpt from publisher-provided RSS description, not a fabricated article summary.
    first=re.split(r'(?<=[.!?。！？])\s+',text,maxsplit=1)[0]
    return first if len(first)<=170 else first[:167].rsplit(' ',1)[0]+'…' if ' ' in first[:167] else first[:167]+'…'
def feed(url,source,kind):
    root=ET.fromstring(get(url)); result=[]
    for item in root.findall('.//item')[:35]:
        title=item.findtext('title'); link=item.findtext('link'); date=item.findtext('pubDate')
        if not title or not link or not date: continue
        try: date=email.utils.parsedate_to_datetime(date).isoformat()
        except (ValueError,TypeError): continue
        result.append({'title':clean_text(title),'link':link,'date':date,'source':source,'kind':kind,'excerpt':excerpt(item.findtext('description'),title) if kind=='F1' else ''})
    return result
feeds=[('https://www.formula1.com/content/fom-website/en/latest/all.xml','Formula 1','F1'),('https://www.motorsport.com/rss/f1/news/','Motorsport.com','F1'),('https://news.google.com/rss/search?q=site%3Apokemongo.com%2Fzh_hant%2Fnews&hl=zh-TW&gl=TW&ceid=TW%3Azh-Hant','Google News · Pokémon GO 官方網站索引','Pokémon GO')]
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
# Grouped field research preserves explicit categories and each task's own rewards.
# Never infer which event a generic field research belongs to.
try:
    fr=j('https://pokelitee.github.io/leak-duck/research_tasks.json')
    if not isinstance(fr,dict) or not any(isinstance(rows,list) and any(isinstance(t,dict) and isinstance(t.get('task'),str) and isinstance(t.get('rewards'),list) for t in rows) for rows in fr.values()):
        raise ValueError('invalid field research')
    data['fieldResearch25']=fr
    states['fieldResearch25']='已同步 '+stamp
except Exception as exc:
    print('fieldResearch25',type(exc).__name__,str(exc)[:100]);states['fieldResearch25']=states.get('fieldResearch25','無資料').split('；')[0]+'；本次更新失敗，保留既有資料'

# Retain previous successful boss roster if the source fails.
try:
    rr=j('https://raw.githubusercontent.com/bigfoott/ScrapedDuck/data/raids.json')
    if not isinstance(rr,list) or not rr or not any(isinstance(x,dict) and x.get('combatPower') for x in rr): raise ValueError('invalid or empty raid roster')
    data['raidBosses24']=rr;states['raidBosses24']='已同步 '+stamp
except Exception as exc:
    print('raidBosses24',type(exc).__name__,str(exc)[:100]);states['raidBosses24']=states.get('raidBosses24','無資料').split('；')[0]+'；本次更新失敗，保留既有資料'
# Store both calendar years independently; never erase a previously fetched season on failure.
calendar_years={}
for race in data.get('calendarRaces24',[])+data.get('races',[]):
    calendar_years.setdefault(str(race.get('season','')), {})[str(race.get('round',''))]=race
cal_status=[]
for yy in (year,year+1):
    try:
        if yy==target and data.get('races') and str(data['races'][0].get('season'))==str(yy) and '失敗' not in states.get('races',''):
            result=data['races']
        else: result=j(f'{base}{yy}/races/?limit=100')['MRData']['RaceTable']['Races']
        if not result: raise ValueError('no published races')
        calendar_years[str(yy)]={str(r['round']):r for r in result};cal_status.append(str(yy)+' 已同步')
    except Exception as exc:
        print('calendar',yy,type(exc).__name__,str(exc)[:100]);cal_status.append(str(yy)+' 未取得新資料（保留既有）')
data['calendarRaces24']=[r for yy in (year,year+1) for r in calendar_years.get(str(yy),{}).values()]
states['calendarRaces24']='；'.join(cal_status)+' · '+stamp


PHOTO_FILES={
'car_mercedes':('2025 Japan GP - Mercedes - W16 - Thursday.jpg','Mercedes W16 · 2025 日本'),
'car_ferrari':('2025 Japan GP - Ferrari - SF-25 - Thursday.jpg','Ferrari SF-25 · 2025 日本'),
'car_red_bull':('2025 Singapore GP - Red Bull - Max Verstappen - FP1.jpg','Red Bull RB21 · 2025 新加坡'),
'car_mclaren':('2025 Japan GP - McLaren - MCL39 - Thursday.jpg','McLaren MCL39 · 2025 日本'),
'car_aston-martin':('2025 Japan GP - Aston Martin - AMR25 - Thursday.jpg','Aston Martin AMR25 · 2025 日本')}
# MediaWiki imageinfo provides the actual thumbnail plus attribution; no fabricated image URLs.
def photo_catalog():
    photos=data.setdefault('photos',{})
    missing=[(k,v) for k,v in PHOTO_FILES.items() if not photos.get(k)]
    if not missing: return
    args={'action':'query','format':'json','formatversion':'2','prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':'500','titles':'|'.join('File:'+f for _,(f,_) in missing)}
    pages=j('https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(args))['query']['pages']
    bytitle={x['title'].replace('_',' '):x for x in pages}
    for k,(f,caption) in missing:
        page=bytitle.get('File:'+f,{})
        if not page.get('imageinfo'): continue
        inf=page['imageinfo'][0]; meta=inf.get('extmetadata',{})
        m=lambda k:clean_text(meta.get(k,{}).get('value',''))
        lic=m('LicenseShortName'); author=m('Artist'); license_url=m('LicenseUrl'); image=inf.get('thumburl') or inf.get('url')
        if not image or not lic or not author or not license_url: continue
        # Only display clearly reusable CC BY / CC BY-SA / CC0 photographs with complete credits.
        if not (lic.startswith('CC BY') or lic.startswith('CC0')): continue
        photos[k]={'image':image,'author':author,'license':lic,'licenseUrl':license_url,'caption':caption,'source':inf.get('descriptionurl') or 'https://commons.wikimedia.org/wiki/File:'+urllib.parse.quote(f.replace(' ','_'))}
    states['photos']=f'已取得 {sum(bool(photos.get(k)) for k in PHOTO_FILES)}/{len(PHOTO_FILES)} 張車隊照片；車手採固定來源；{stamp}'
try: photo_catalog()
except Exception as exc:
    print('photos',type(exc).__name__,str(exc)[:100]);states['photos']='照片來源暫時無法連線；保留已有照片'
# All species names where PokéAPI supplies English + Traditional Chinese. Cache for 30 days.
try:
    if not data.get('pokemonNames') or (now.date()-dt.date.fromisoformat(data.get('namesDate','2000-01-01'))).days>=30:
        raw=get('https://raw.githubusercontent.com/PokeAPI/pokeapi/master/data/v2/csv/pokemon_species_names.csv').decode('utf-8-sig')
        names={}
        for row in csv.DictReader(io.StringIO(raw)):
            lang=row['local_language_id']
            if lang in ('4','9'):names.setdefault(row['pokemon_species_id'],{})[lang]=row['name']
        lookup={v['9'].lower():v['4'] for v in names.values() if '9' in v and '4' in v}
        if len(lookup)<500: raise ValueError('incomplete names')
        data['pokemonNames']=lookup;data['namesDate']=now.date().isoformat()
    states['pokemonNames']='已取得 '+str(len(data.get('pokemonNames',{})))+' 組寶可夢中英名稱'
except Exception as exc:
    print('pokemonNames',type(exc).__name__,str(exc)[:100]);states['pokemonNames']='譯名來源暫時無法更新；保留既有詞庫'
# MyMemory free public translation API. Only public article headlines/short excerpts and event text.
# Limit both number per run and persisted character budget per UTC day (under 5000 free quota).
# Shared runner quota may be lower; errors must not overwrite good translations.
translations=data.setdefault('translations',{})
usage=data.setdefault('translationUsage',{})
day=now.date().isoformat()
if usage.get('day')!=day: usage={'day':day,'chars':0};data['translationUsage']=usage
candidates=[]
def add(t):
    t=clean_text(t)
    if t and len(t.encode('utf-8'))<=480 and re.search('[A-Za-z]',t) and not re.search(r'[\u3400-\u9fff]',t):candidates.append(t)
# Prioritize new event names, news headlines, actual RSS excerpts, then activity rules.
for e in data.get('events',[]):add(e.get('name'))
for x in data.get('raidBosses24',[]):add(x.get('name'))
# Task wording has priority over news; translations are always tied to the exact source text.
for group, rows in data.get('fieldResearch25',{}).items():
    add(group)
    for row in rows:
        if isinstance(row,dict):add(row.get('task'))
for n in data.get('news',[])[:40]:add(n.get('title'))
for n in data.get('news',[])[:30]:add(n.get('excerpt'))
def event_texts(x):
    if isinstance(x,dict):
        for k,v in x.items():
            if k in ('text','description','name') and isinstance(v,str):
                if k!='name' or ' ' in v:add(v)
            elif k=='bonusDisclaimers' and isinstance(v,list):
                for t in v:add(t)
            elif isinstance(v,(dict,list)):event_texts(v)
    elif isinstance(x,list):
        for v in x:event_texts(v)
for e in data.get('events',[]):event_texts(e.get('extraData'))
# De-duplicate, retain only current entries plus up to 2000 recent cache entries.
candidates=list(dict.fromkeys(candidates))
new_count=0;attempts=0;failure=False
for t in candidates:
    if t in translations:continue
    if usage.get('chars',0)+len(t)>4000 or attempts>=12:break
    usage['chars']=usage.get('chars',0)+len(t);attempts+=1
    try:
        u='https://api.mymemory.translated.net/get?'+urllib.parse.urlencode({'q':t,'langpair':'en|zh-TW'})
        res=j(u); value=clean_text(res.get('responseData',{}).get('translatedText',''))
        if str(res.get('responseStatus'))!='200' or res.get('quotaFinished') or not re.search(r'[\u3400-\u9fff]',value) or any(w in value.upper() for w in ['MYMEMORY WARNING','INVALID LANGUAGE','QUERY LENGTH LIMIT']):raise ValueError('unavailable translation')
        translations[t]=value;new_count+=1
    except Exception as exc:
        print('translation',type(exc).__name__,str(exc)[:100]);failure=True;break
if len(translations)>2500:
    active={k:translations[k] for k in candidates if k in translations}
    active.update({k:v for k,v in list(translations.items())[-500:] if k not in active});data['translations']=active
states['translation']=f'本次新增 {new_count} 則；{sum(t in translations for t in candidates)}/{len(candidates)} 則已快取；每日使用 {usage.get("chars",0)}/4000 字元'+('；服務暫不可用，未翻譯內容保留原文' if failure else '')

data['stamp']=stamp+'（背景檢查時間，個別來源狀態見首頁）'; OUT.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
