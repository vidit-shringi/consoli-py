"""Read a single compatible Internet Archive HTTPS web seed from local metadata.
No BitTorrent connection, peer exchange, tracker calls or seeding.
"""
from pathlib import Path
from urllib.parse import quote,urlsplit,urljoin
import urllib.request as web
import io,re

LIMIT=4*1024**2

def decode(data):
    if len(data)>LIMIT:raise ValueError('Torrent metadata too large.')
    file=io.BytesIO(data)
    budget=40000
    def number(first,delimiter):
        s=first
        while len(s)<21:
            ch=file.read(1)
            if ch==delimiter and s and s!=b'-':return int(s)
            if not ch.isdigit() and not (ch==b'-' and not s):break
            s+=ch
        raise ValueError('Invalid torrent number.')
    def read(depth=0):
        nonlocal budget
        budget-=1
        if depth>16 or budget<0:raise ValueError('Metadata too complex.')
        ch=file.read(1)
        if ch==b'i':return number(b'',b'e')
        if ch.isdigit():
            size=number(ch,b':')
            if not 0<=size<=LIMIT:raise ValueError('Invalid string length.')
            value=file.read(size)
            if len(value)==size:return value
        if ch in (b'd',b'l'):
            result={} if ch==b'd' else []
            while True:
                marker=file.read(1)
                if marker==b'e':return result
                if not marker:break
                file.seek(-1,1)
                item=read(depth+1)
                if ch==b'd':
                    if type(item)!=bytes or item in result:raise ValueError('Invalid metadata key.')
                    result[item]=read(depth+1)
                else:result.append(item)
        raise ValueError('Malformed torrent file.')
    result=read()
    if file.read(1) or not isinstance(result,dict):raise ValueError('Invalid torrent file.')
    return result

def source(path,formats):
    with path.open('rb') as f:meta=decode(f.read(LIMIT+1))
    seeds=meta.get(b'url-list',[])
    if isinstance(seeds,bytes):seeds=[seeds]
    if not isinstance(seeds,list) or b'https://archive.org/download/' not in seeds:
        raise ValueError('Needs an Internet Archive HTTPS web seed. Peer downloads are disabled.')
    def component(b):
        if not isinstance(b,bytes):raise ValueError('Invalid path.')
        s=b.decode('utf-8')
        if not s or not s.isprintable() or s.startswith('.') or len(b)>180 or '/' in s or chr(92) in s or '%' in s:
            raise ValueError('Unsafe metadata path.')
        return s
    info=meta.get(b'info')
    if not isinstance(info,dict) or not isinstance(info.get(b'files'),list):raise ValueError('Expected a multi-file archive.')
    root=component(info.get(b'name'))
    if not re.fullmatch('[A-Za-z0-9_][A-Za-z0-9_.-]*',root):raise ValueError('Invalid item name.')
    candidates=[]
    for entry in info[b'files']:
        if not isinstance(entry,dict) or not isinstance(entry.get(b'path'),list):raise ValueError('Invalid file list.')
        parts=[component(part) for part in entry[b'path']]
        if not parts or len(parts)>16:raise ValueError('Invalid archive path.')
        if Path(parts[-1]).suffix.lower() not in formats:continue
        size=entry.get(b'length')
        if type(size)!=int or not 0<size<=2*1024**3:raise ValueError('File exceeds 2 GiB or has no size.')
        candidates.append(('https://archive.org/download/'+root+'/'+'/'.join(quote(x,safe='') for x in parts),size))
    if len(candidates)!=1:raise ValueError('Expected one game or game ZIP in this torrent.')
    return candidates[0]

class ArchiveOnly(web.HTTPRedirectHandler):
    max_redirections=4
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        dest=urlsplit(urljoin(req.full_url,newurl))
        if dest.scheme!='https' or not re.fullmatch(r'(?:[a-z0-9-]+\.)*archive\.org',dest.netloc) or dest.path.startswith('/account/'):
            raise ValueError('Archive redirect blocked. Import a local copy instead.')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
