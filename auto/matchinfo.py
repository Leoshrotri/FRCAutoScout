"""Public match context. Accept only TBA pages that embed this exact video."""
import html
import json
import re
import requests

ROOT = 'https://www.thebluealliance.com'
YEAR = '2026'


def parse(page, key, match):
    if not re.search(r'youtube(?:-nocookie)?\.com/(?:embed/|v/|watch\?v=)' + re.escape(key) + r'(?=["?&])', page):
        return None
    teams = re.findall(r'<a href="/team/\d+/\d{4}">([0-9]+[A-Z]?)</a>', page)
    if len(teams) != 6 or len(set(teams)) != 6:
        return None
    scores = {}
    for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>', page, re.S):
        cells = [re.sub('<[^>]+>', '', c).strip() for c in re.findall('<td[^>]*>(.*?)</td>', row, re.S)]
        if len(cells) == 3 and (cells[1].endswith('Fuel') or cells[1] == 'Total Fuel Points'):
            if cells[0].isdigit() and cells[2].isdigit() and 'red' in row and 'blue' in row:
                scores[cells[1]] = [int(cells[0]), int(cells[2])]
    return dict(match=match, teams=teams, scores=scores)


def lookup(key, cache):
    if re.fullmatch('file[0-9a-f]{7}', key):
        return None
    path = cache / (key + '-match.json')
    try:
        if path.exists():
            return json.loads(path.read_text())
        def get(url):
            res = requests.get(url, timeout=4)
            res.raise_for_status()
            return res
        title = get('https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v='+key+'&format=json').json()['title']
        qual = re.search(r'\b(?:Qualification|Quals?|QM)\s*(?:Match\s*)?#?(\d+)\b', title, re.I)
        if not qual:
            return None
        events = cache / (YEAR + '-events.html')
        if not events.exists():
            events.write_text(get(ROOT+'/events/'+YEAR).text)
        norm = lambda s: ' '+re.sub('[^a-z0-9]+',' ',html.unescape(s).lower()).strip()+' '
        options = [(len(norm(name)), code) for code, name in re.findall(r'href="/event/(2026[a-z0-9]+)" title="([^"]+)"', events.read_text()) if norm(name) in norm(title)]
        for _, code in sorted(set(options), reverse=True)[:2]:
            match = code+'_qm'+qual[1]
            info = parse(get(ROOT+'/match/'+match).text, key, match)
            if info:
                path.write_text(json.dumps(info))
                return info
    except (requests.RequestException, OSError, ValueError, KeyError):
        pass
    return None
