"""V6 mention index. Only public reference strings and prior index labels may leave this job."""
import json,sqlite3,os,re,sys,hashlib,unicodedata,subprocess,collections
from pathlib import Path
import ahocorasick
import audit
prior = ["Ellen DeGeneres","Jeffrey Epstein","Ghislaine Maxwell","Bill Clinton","Donald Trump","Elon Musk","Noam Chomsky","Woody Allen","Soon-Yi Previn","Bill Richardson","Prince Andrew","Sarah Kellen","Lesley Groff","Nadia Marcinkova","Adriana Ross","Darren Indyke","Richard Kahn","Jean-Luc Brunel","Philip Levine","Frédéric Fekkai","Alexander Acosta","Hector Balderas","Maurene Comey","Tova Noel","Michael Thomas","Daniel Hillis","Joshua Cooper Ramo","Ed Boyden","Greg Wyler","Larry Visoski","Warren Epstein","Emmy Tayler","Robin Plant","Didier Cazaudumec","Sophie Biddle","Jack Robertson","Matt Griffs","Celina Dubin","Glenn Dubin","Eva Dubin","Celina Midelfart","Clare Hazell-Iveagh","Douglas Schoettle","Alberto Pinto","Linda Pinto","Gary Kerney","Mary Kerney","Chori Krove","Adam Perry Lang","Fleur Perry Lang","Phillipe Mugnier","Francois Verenia","Shelley Lewis","Gary Roxburgh","Kelly Spamm","Ricardo Legoretta","Marvin Minsky","Henry Jarecki","Jonathan Mano","Pete Rotholg","Cindy Lopez","Dan Maran","Nick Simmonds","Brent Tindall","Magale Blachou","Diane Fleetwood","Andrea Mitrovich","David Mullen","Jennifer Kalin","Alex Resnick","Natalie Simanova","Tatiana Kovylina","Bill Hammond","Igor Zinoviev","Kathryn Kucka (Beaton)","Vanessa Breuer","Billy Dimauro","William Barr","Les Wexner","Hillary Clinton","Ted Waitt","Howard Lutnick","Pam Bondi","Bill Gates","Leon Black","Doug Band","Kathryn Ruemmler","Jes Staley"]
other = """Alan Dershowitz|Alexander Acosta|George Mitchell|Bill Gates|Melinda Gates|Boris Nikolic|Larry Summers|Lawrence Summers|Leon Black|Ehud Barak|Leslie Wexner|David Copperfield|Michael Jackson|Kevin Spacey|Naomi Campbell|Chris Tucker|Oprah Winfrey|Stephen Hawking|Richard Branson|Brett Ratner|Alec Baldwin|Leonardo DiCaprio|Cameron Diaz|Bruce Willis|Cate Blanchett|George Lucas|Al Gore|George Bush|George W Bush|Barack Obama|Michelle Obama|Joe Biden|Kamala Harris|Michelle Pfeiffer|Katy Perry|Mick Jagger|Courtney Love|Madonna Ciccone|Dustin Hoffman|Elizabeth Hurley|David Blaine|David Geffen|Elton John|Rupert Murdoch|Warren Buffett|Mark Zuckerberg|Jeff Bezos|Sergey Brin|Larry Page|Peter Thiel|Reid Hoffman|Mark Cuban|Tim Cook|Steve Jobs|Larry Ellison|Richard Dawkins|Steven Pinker|Lawrence Krauss|Martin Nowak|Joi Ito|Seth Lloyd|George Church|Lisa Randall|Robert Trivers|John Brockman|Michael Wolff|Steve Bannon|Steven Bannon|Tom Barrack|Steve Tisch|Mehmet Oz|Casey Wasserman|Miroslav Lajcak|Peter Mandelson|Sarah Ferguson|Prince Charles|Prince Harry|Queen Elizabeth|Tony Blair|Gordon Brown|David Cameron|Boris Johnson|Vladimir Putin|Emmanuel Macron|Angela Merkel|Justin Trudeau|Benjamin Netanyahu|Shimon Peres|Ariane de Rothschild|Lynn Forester|Evelyn de Rothschild|Sultan Ahmed bin Sulayem|Mohammed bin Salman|Jamie Dimon|Mary Erdoes|James Staley|Deutsche Bank AG|Glenn Greenwald|Julie Brown|Brad Edwards|David Boies|Jack Scarola|Sigrid McCawley|Dershowitz Alan|Kenneth Starr|Roy Black|Jay Lefkowitz|Alan Garten|Jack Goldberger|Richard Berman|Alison Nathan|Loretta Preska|Geoffrey Berman|Audrey Strauss|Damian Williams|Todd Blanche|Kash Patel|James Comey|Robert Mueller|Christopher Wray|Merrick Garland|Eric Holder|Janet Reno|Alberto Gonzales|Rod Rosenstein|Alex Acosta|John Ashcroft|Donald J Trump|William Clinton|Hillary Rodham Clinton|William Gates|Harvey Weinstein|Donatella Versace|Vera Wang|Diane von Furstenberg|Anderson Cooper|Katie Couric|Charlie Rose|George Stephanopoulos|Barbara Walters|Rupert Everett|Ralph Fiennes|Robert De Niro|Tom Hanks|Will Smith|Matt Damon|Ben Affleck|Jennifer Aniston|Gwyneth Paltrow|Brad Pitt|Angelina Jolie|Demi Moore|Steven Spielberg|Jay Leno|Jimmy Kimmel|David Letterman|Beyonce Knowles|Taylor Swift|Kanye West|Jay Z|Kevin Hart|Portia de Rossi|Ellen DeGeneres|Kris Jenner|Kim Kardashian|Kylie Jenner|Ghislaine Maxwell|Robert Maxwell|Isabel Maxwell|Christine Maxwell|Mark Epstein|Alfredo Rodriguez|Juan Alessi|David Rodgers|Lawrence Visoski|Emmy Taylor|Andrew Mountbatten Windsor|William Barr|Pamela Bondi|Theodore Waitt|Douglas Band|William Richardson|Reinaldo Avila da Silva|Jack Lang|Thorbjorn Jagland|Kjell Magne Bondevik|Mette Marit|Terje Rod Larsen|Mona Juul|Deepak Chopra|Sanjay Gupta|Noam Chomsky|Valeria Chomsky|David Brooks|Thomas Friedman|Edward Snowden|Julian Assange|Richard Feynman|Albert Einstein|Isaac Newton|Charles Darwin""".split('|')
def norm(n):
    return ' '.join(re.findall(r'[a-z]+',unicodedata.normalize('NFKD',n).encode('ascii','ignore').decode().lower()))
refs={}
def add(n,source):
    n=n.replace(' (Beaton)','').strip()
    if not 2<=len(n.split())<=6 or not re.fullmatch(r"[A-Za-zÀ-ž .’'-]{6,70}",n):return
    k=norm(n)
    if k.count(' ') and min(map(len,(k.split()[0],k.split()[-1])))>=2:refs.setdefault(k,(n,source))
for n in prior:add(n,'Profile')
for n in other:
    if n not in ['Deutsche Bank AG','Dershowitz Alan']:add(n,'Reference')
def get(url):
    return json.loads(subprocess.check_output(['curl','-fsSL','--retry','2','--max-time','40',url]))
def extend():
    for group in ['current','historical']:
        try:
            data=get('https://unitedstates.github.io/congress-legislators/legislators-'+group+'.json')
            for row in data:
                if max(t['end'][:4] for t in row['terms'])<'1980':continue
                name=row['name']
                for key in ('first','nickname'):
                    if name.get(key):add(name[key]+' '+name['last'],'Congress')
        except Exception as e: print(group,'unavailable',type(e).__name__)
    try:
        for row in get('https://api.nobelprize.org/v1/laureate.json')['laureates']:
            if row.get('surname') and row.get('firstname'):
                add(row['firstname']+' '+row['surname'],'Nobel')
                add(row['firstname'].split()[0]+' '+row['surname'],'Nobel')
    except Exception as e:print('Nobel unavailable',type(e).__name__)
def scan(c):
    auto=ahocorasick.Automaton()
    for k in refs:auto.add_word(' '+k+' ',k)
    auto.make_automaton()
    result={}
    headers=re.compile(r'(?im)^[ \t>]{0,20}(from|to|cc|bcc|sent|subject|date)[ \t]*:[ \t]*([^\r\n]{1,180})')
    candidate=re.compile(r"^([A-Z][a-z]{2,20}) +([A-Z][a-z]{2,24})(?= *[<(\[]| *$)")
    new=collections.Counter()
    cleanup=bytes.maketrans(bytes(range(256)),bytes(x if 97<=x<=122 else 32 for x in range(256)))
    def tokenize(t):return ' '+b' '.join(t.encode().lower().translate(cleanup).split()).decode()+' '
    marker=re.compile(r'(?i)\bEFTA[0-9]{7,10}\b')
    rows=hits=0
    for doc,num,t in c.execute("select efta_number,page_number,text_content from pages"):
        rows+=1
        if rows%500000==0:print('Scanned',rows,flush=True)
        if not isinstance(t,str) or not t:continue
        words=tokenize(t)
        keys={v for _,v in auto.iter(words)}
        hdr=list(headers.findall(t)) if ':' in t and any(h in words for h in (' from ',' to ',' cc ',' bcc ',' sent ',' subject ',' date ')) else []
        for field,v in hdr:
            if field.lower() in ('from','to','cc','bcc'):
                a=candidate.search(v)
                if a and norm(a[0]) not in refs:new[hashlib.sha256(a[0].lower().encode()).digest()[:12]]+=1
        if not keys:continue
        hits+=1
        sig=hashlib.sha256(' '.join(marker.sub('',t).lower().split()).encode()).digest()[:12]
        kind='Other'
        if any(w in words for w in (' deposition ',' district court ',' plaintiff ',' defendant ',' grand jury ')):kind='Legal'
        elif any(w in words for w in (' flight log ',' passenger manifest ',' flight itinerary ')):kind='Travel'
        elif len(hdr)>=2:kind='Email'
        elif any(w in words for w in (' associated press ',' reuters ',' newsletter ',' unsubscribe ',' new york times ')):kind='Media'
        elif any(w in words for w in (' federal bureau of investigation ',' interview report ',' palm beach police ')):kind='Agency'
        for key in keys:
            typ=kind
            if any(f.lower() in ('from','to','cc','bcc') and ' '+key+' ' in tokenize(v) for f,v in hdr):typ='Header'
            a=result.setdefault(key,[0,set(),set(),collections.Counter(),{}])
            a[0]+=1;a[1].add(doc);a[2].add(sig);a[3][typ]+=1
            if re.fullmatch(r'EFTA\d{8}',str(doc)) and isinstance(num,int):
                samples=a[4].setdefault(typ,{})
                if len(samples)<2:samples.setdefault(doc,num)
    print('SCAN',json.dumps([rows,hits,len(refs),len(result),len(new),sum(1 for n in new.values() if n>=2),dict(collections.Counter(v[1] for v in refs.values()))]))
    for key,(n,docs,sigs,counts,examples) in sorted(result.items()):
        print('ROW',json.dumps([*refs[key],n,len(docs),len(sigs),counts,examples],separators=(',',':')))
if __name__=='__main__':
    target=Path(os.environ['RUNNER_TEMP'])/'names-v6.db'
    extend()
    audit.fetch(target)
    with sqlite3.connect(target.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        db.execute('pragma trusted_schema=off')
        db.execute('pragma query_only=on')
        scan(db)

