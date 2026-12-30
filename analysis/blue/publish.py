from build import *
o=analyze()
s=open('site.html').read().replace('__PATH__',json.dumps([list(map(float,l.split())) for l in open('path.txt')])).replace('__DATA__',json.dumps(o,separators=(',',':'))).replace('__MEDIA__',base64.b64encode(open('feed.mp4','rb').read()).decode())
open('../../outputs/Mirage-Q47.html','w').write(s)
