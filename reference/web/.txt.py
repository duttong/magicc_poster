import sys,html,re
s=open(sys.argv[1],errors="ignore").read()
s=re.sub(r"(?is)<(script|style|nav|header|footer)\b.*?</\1>","",s)
s=re.sub(r"<[^>]+>"," ",s); s=html.unescape(s)
print(re.sub(r"\s+"," ",s))
