"""Write the Universal Declaration of Human Rights as reference text (one file per article).

    python -X utf8 tools/constitution/udhr.py <download dir> <out dir> <lang: en|fr> [--check]

Downloads the text published by the United Nations (SOURCES[lang]; General Assembly resolution 217 A (III) of
10 December 1948), keeps its sha256, and writes preamble.md and article-01.md ... article-30.md from the page's
headings ("Préambule"/"Preamble", "Article premier"/"Article 1", ...) and paragraphs. --check compares every
paragraph, ignoring whitespace, with the page's plain text and prints "N/N match".
"""
import hashlib, html, os, re, sys, urllib.request

SOURCES = {'en': 'https://www.un.org/en/about-us/universal-declaration-of-human-rights',
           'fr': 'https://www.un.org/fr/about-us/universal-declaration-of-human-rights'}


def clean(x):
    x = html.unescape(re.sub(r'<[^>]+>', '', x)).replace('\xa0', ' ')
    return re.sub(r'\s+', ' ', x).strip()


def build(page):
    start = re.search(r'<h2[^>]*>\s*(Preamble|Préambule)\s*</h2>', page)
    end = page.find('</div>', page.find('Article 30</h2>'))
    body = page[start.start():end]
    files, name, cur = {}, None, []
    for m in re.finditer(r'<(h2|p|li)\b[^>]*>(.*?)</\1>', body, flags=re.S):
        tag, x = m.group(1), clean(m.group(2))
        if not x:
            continue
        if tag == 'h2':
            if name:
                files[name] = '\n\n'.join(cur) + '\n'
            n = re.match(r'Article (\d+|premier)$', x)
            name = 'preamble.md' if not n else 'article-%02d.md' % (1 if n.group(1) == 'premier' else int(n.group(1)))
            cur = ['# ' + x]
        else:
            cur.append(x)
    files[name] = '\n\n'.join(cur) + '\n'
    return files


def main():
    d, out, lang = sys.argv[1], sys.argv[2], sys.argv[3]
    f = os.path.join(d, 'udhr-%s.html' % lang)
    if not os.path.exists(f):
        req = urllib.request.Request(SOURCES[lang], headers={'User-Agent': 'Mozilla/5.0'})
        open(f, 'wb').write(urllib.request.urlopen(req, timeout=60).read())
    raw = open(f, 'rb').read()
    print('sha256', hashlib.sha256(raw).hexdigest())
    page = raw.decode('utf-8')
    files = build(page)
    assert len(files) == 31, len(files)
    os.makedirs(out, exist_ok=True)
    for n, t in files.items():
        open(os.path.join(out, n), 'w', encoding='utf-8', newline='\n').write(t)
    if '--check' in sys.argv:
        plain = re.sub(r'\s+', '', clean(page))
        paras = [re.sub(r'^# ', '', p) for t in files.values() for p in t.strip().split('\n\n')]
        ok = sum(re.sub(r'\s+', '', p) in plain for p in paras)
        print('%d/%d match' % (ok, len(paras)))
    print(len(files), 'files')


if __name__ == '__main__':
    main()
