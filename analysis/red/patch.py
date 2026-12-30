from pathlib import Path
p=Path('red/assemble.py')
s=p.read_text()
a=s.index("sub('__PATH__'")
s=s[:a]+'''sub("let text=hidden?'9995 ?':'9995',pw=hidden?92:76,top=y>737?-u-32:u+4;", """let text=hidden?'9995 ?':'9995',pw=hidden?92:76,top=u+4;
 if(t>153.4 && t<171.9){
   ctx.translate(-w-44,-u+3);top=-14;
 } else if(y>=710) {ctx.translate(-w-48,0);top=-20}
""")
sub("Red finishes with 406 fuel and 30 foul points.", "The live graphic holds at 432. Red finishes with 436 points, including 406 fuel.")
sub("The official 436 points include 30 foul points.", "The live graphic holds at 432. The <a href=\"https://www.youtube.com/watch?v=fsCkn4IcjmE&amp;t=204s\">final results screen</a> shows 436 points, including 406 fuel and 30 foul points.")
sub("let text=hidden?'9995 ?':'9995',pw=hidden?92:76", "let text=hidden?'9995 ?':'9995',pw=hidden?92:76")
sub("const mine=shots.filter(s=>s.r)", "const mine=shots.filter(s=>s.r)")
sub("dec=t=>tm(t)+'.'+Math.floor(t*10)%10", "dec=t=>tm(t)+'.'+String(Math.floor(t*100+.00001)%100).padStart(2,'0')")
sub("$('.nonexistent')","") if False else None
sub("v.currentTime+.01", "v.currentTime+.005")
sub("v.currentTime-.01", "v.currentTime-.005")
sub("A range appears when the run total is clearer than individual outcomes. It narrows as shots arrive.", "When individual outcomes are unclear, the counter shows a range until the run ends.")
sub("v.onloadedmetadata=()=>go(156.4)", "v.onloadedmetadata=()=>go(156.4)")
''' .replace('href="https://www.youtube.com/watch?v=fsCkn4IcjmE&amp;t=204s"',"href='https://www.youtube.com/watch?v=fsCkn4IcjmE&amp;t=204s'")+s[a:]
p.write_text(s)
