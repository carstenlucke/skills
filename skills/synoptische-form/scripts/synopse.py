#!/usr/bin/env python3
"""synopse.py – Änderungen in .docx-Dateien in synoptischer Form (THM-Konvention).

Konvention: neuer Text = rote Schrift (#EE0000), gelöschter Text = rot und
durchgestrichen. Keine Word-Änderungsnachverfolgung, sondern echte Formatierung.

Befehle:
  dump IN.docx [--nur-aenderungen]      Text mit Markern {+neu+} [-alt-] ausgeben
  pruefen IN.docx                       Konventionsverstöße und Statistik melden
  anwenden IN.docx EDITS.json OUT.docx  Änderungen synoptisch eintragen
  aus-nachverfolgung IN.docx OUT.docx   Word-Nachverfolgung -> synoptische Form
  lesefassung IN.docx OUT.docx          neue Fassung (Löschungen weg, Rot -> schwarz)
  altfassung IN.docx OUT.docx           alte Fassung (Einfügungen weg, Streichung weg)

Nur Python-Standardbibliothek. Details zu EDITS.json: SKILL.md.
"""
import argparse
import copy
import difflib
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
W = '{%s}' % W_NS
XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'
ROT = 'EE0000'
PART_RE = re.compile(r'^word/(document|header\d*|footer\d*|footnotes|endnotes)\.xml$')

# Reihenfolge der Kindelemente von w:rPr laut Schema (Word ist hier empfindlich)
RPR_ORDER = ['rStyle', 'rFonts', 'b', 'bCs', 'i', 'iCs', 'caps', 'smallCaps', 'strike',
             'dstrike', 'outline', 'shadow', 'emboss', 'imprint', 'noProof', 'snapToGrid',
             'vanish', 'webHidden', 'color', 'spacing', 'w', 'kern', 'position', 'sz',
             'szCs', 'highlight', 'u', 'effect', 'bdr', 'shd', 'fitText', 'vertAlign',
             'rtl', 'cs', 'em', 'lang', 'eastAsianLayout', 'specVanish', 'oMath',
             'ins', 'del', 'moveFrom', 'moveTo', 'rPrChange']

TRACK_FORMAT_TAGS = ['rPrChange', 'pPrChange', 'sectPrChange', 'tblPrChange', 'trPrChange',
                     'tcPrChange', 'tblPrExChange', 'tblGridChange', 'numberingChange',
                     'cellIns', 'cellDel', 'cellMerge', 'moveFromRangeStart',
                     'moveFromRangeEnd', 'moveToRangeStart', 'moveToRangeEnd']


# --------------------------------------------------------------------------- XML/Zip

def parse_xml(raw):
    text = raw.decode('utf-8')
    for prefix, uri in re.findall(r'xmlns:([\w.-]+)="([^"]*)"', text):
        try:
            ET.register_namespace(prefix, uri)
        except ValueError:
            pass
    body = re.sub(r'^\s*<\?xml[^>]*\?>', '', text, count=1)
    root_tag = re.search(r'<[^!?][^>]*>', body).group(0)
    return ET.fromstring(raw), root_tag


def serialize_xml(root, orig_tag):
    # ElementTree verwirft ungenutzte Namespace-Deklarationen; Word braucht sie
    # (mc:Ignorable). Daher den Original-Wurzeltag wiederherstellen.
    out = ET.tostring(root, encoding='unicode')
    new_tag = re.match(r'<[^>]*>', out).group(0)
    have = set(re.findall(r'xmlns:([\w.-]+)=', orig_tag))
    extra = ''.join(d for d in re.findall(r'\s+xmlns:[\w.-]+="[^"]*"', new_tag)
                    if re.search(r'xmlns:([\w.-]+)=', d).group(1) not in have)
    base = orig_tag[:-2] if orig_tag.endswith('/>') else orig_tag[:-1]
    tag = base.rstrip() + extra + ('/>' if new_tag.endswith('/>') else '>')
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
            + tag + out[len(new_tag):]).encode('utf-8')


class Docx:
    def __init__(self, path):
        with zipfile.ZipFile(path) as z:
            self.infos = z.infolist()
            self.data = {i.filename: z.read(i.filename) for i in self.infos}
        self.parts = {}

    def part(self, name):
        if name not in self.parts:
            self.parts[name] = parse_xml(self.data[name])
        return self.parts[name][0]

    def content_parts(self):
        names = [n for n in self.data if PART_RE.match(n)]
        return sorted(names, key=lambda n: (n != 'word/document.xml', n))

    def save(self, path):
        for name, (root, tag) in self.parts.items():
            self.data[name] = serialize_xml(root, tag)
        with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
            for info in self.infos:
                z.writestr(info, self.data[info.filename])


# --------------------------------------------------------------------------- Runs

def local(el):
    return el.tag.split('}', 1)[1] if '}' in el.tag else el.tag


def parent_map(root):
    return {c: p for p in root.iter() for c in p}


def runs_of(p):
    """Runs eines Absatzes (auch in Hyperlinks/Inhaltssteuerelementen), ohne verschachtelte Absätze."""
    for child in p:
        if child.tag == W + 'r':
            yield child
        elif child.tag not in (W + 'p', W + 'pPr'):
            yield from runs_of(child)


def is_on(el):
    return el is not None and el.get(W + 'val', 'true').lower() not in ('0', 'false', 'off', 'none')


def is_red(val):
    if not val or not re.fullmatch(r'[0-9A-Fa-f]{6}', val):
        return False
    r, g, b = int(val[0:2], 16), int(val[2:4], 16), int(val[4:6], 16)
    return r >= 0xB0 and g <= 0x50 and b <= 0x50


def run_color(run):
    rp = run.find(W + 'rPr')
    c = rp.find(W + 'color') if rp is not None else None
    return c.get(W + 'val') if c is not None else None


def run_struck(run):
    rp = run.find(W + 'rPr')
    return rp is not None and (is_on(rp.find(W + 'strike')) or is_on(rp.find(W + 'dstrike')))


def run_kind(run):
    if not is_red(run_color(run)):
        return 'norm'
    return 'del' if run_struck(run) else 'ins'


def run_text(run):
    out = []
    for c in run:
        t = c.tag
        if t in (W + 't', W + 'delText'):
            out.append(c.text or '')
        elif t in (W + 'tab', W + 'ptab'):
            out.append('\t')
        elif t in (W + 'br', W + 'cr'):
            out.append('\n')
        elif t == W + 'noBreakHyphen':
            out.append('-')
        elif t == W + 'sym':
            out.append('□')
    return ''.join(out)


def get_rpr(run, create=True):
    rp = run.find(W + 'rPr')
    if rp is None and create:
        rp = ET.Element(W + 'rPr')
        run.insert(0, rp)
    return rp


def set_rpr(rp, name, attrs=None):
    el = rp.find(W + name)
    if el is None:
        el = ET.Element(W + name)
        idx = RPR_ORDER.index(name)
        pos = len(rp)
        for i, ch in enumerate(rp):
            ln = local(ch)
            if ln in RPR_ORDER and RPR_ORDER.index(ln) > idx:
                pos = i
                break
        rp.insert(pos, el)
    el.attrib.clear()
    for k, v in (attrs or {}).items():
        el.set(W + k, v)
    return el


def drop_rpr(rp, *names):
    if rp is None:
        return
    for n in names:
        for el in rp.findall(W + n):
            rp.remove(el)


def mark_ins(run):
    rp = get_rpr(run)
    drop_rpr(rp, 'strike', 'dstrike')
    set_rpr(rp, 'color', {'val': ROT})


def mark_del(run):
    rp = get_rpr(run)
    drop_rpr(rp, 'dstrike')
    set_rpr(rp, 'strike')
    set_rpr(rp, 'color', {'val': ROT})


def unmark(run):
    rp = run.find(W + 'rPr')
    if rp is None:
        return
    for c in rp.findall(W + 'color'):
        if is_red(c.get(W + 'val')):
            rp.remove(c)
    drop_rpr(rp, 'strike', 'dstrike')
    if len(rp) == 0:
        run.remove(rp)


def set_text(t, s):
    t.text = s
    t.set(XML_SPACE, 'preserve')


def make_run(text, base_rpr, kind='ins'):
    run = ET.Element(W + 'r')
    rp = copy.deepcopy(base_rpr) if base_rpr is not None else ET.Element(W + 'rPr')
    drop_rpr(rp, 'ins', 'del', 'moveFrom', 'moveTo', 'rPrChange')
    run.append(rp)
    for i, line in enumerate(text.split('\n')):
        if i:
            run.append(ET.Element(W + 'br'))
        for j, piece in enumerate(line.split('\t')):
            if j:
                run.append(ET.Element(W + 'tab'))
            if piece:
                t = ET.SubElement(run, W + 't')
                set_text(t, piece)
    (mark_del if kind == 'del' else mark_ins)(run)
    return run


def para_mark_rpr(p):
    ppr = p.find(W + 'pPr')
    return ppr.find(W + 'rPr') if ppr is not None else None


def first_rpr(p):
    for r in runs_of(p):
        if r.find(W + 'rPr') is not None and run_text(r).strip():
            return r.find(W + 'rPr')
    return para_mark_rpr(p)


# --------------------------------------------------------------------------- Absatzmodell

def norm(s):
    return s.replace(' ', ' ').replace(' ', ' ')


def segments(p):
    return [(r, run_text(r), run_kind(r)) for r in runs_of(p)]


def current_text(p):
    return norm(''.join(t for _, t, k in segments(p) if k != 'del'))


def marked_text(p):
    out, state = [], 'norm'
    close = {'ins': '+}', 'del': '-]', 'norm': ''}
    opn = {'ins': '{+', 'del': '[-', 'norm': ''}
    for _, t, k in segments(p):
        if not t:
            continue
        if k != state:
            out.append(close[state] + opn[k])
            state = k
        out.append(t)
    out.append(close[state])
    return norm(''.join(out)).replace('\t', ' ').replace('\n', ' ⏎ ')


def explode(p):
    """Runs mit mehreren Inhaltselementen in Einzel-Runs zerlegen."""
    pm = parent_map(p)
    for run in list(runs_of(p)):
        content = [c for c in run if c.tag != W + 'rPr']
        if len(content) <= 1:
            continue
        parent = pm[run]
        idx = list(parent).index(run)
        rp = run.find(W + 'rPr')
        parent.remove(run)
        for k, c in enumerate(content):
            nr = ET.Element(run.tag, dict(run.attrib))
            if rp is not None:
                nr.append(copy.deepcopy(rp))
            nr.append(c)
            parent.insert(idx + k, nr)


def positioned(p):
    """[(run, start, end, kind)] in Koordinaten des aktuellen Texts (Löschungen = Breite 0)."""
    out, pos = [], 0
    for r, t, k in segments(p):
        if k == 'del':
            out.append((r, pos, pos, k))
        else:
            out.append((r, pos, pos + len(t), k))
            pos += len(t)
    return out


def split_at(p, cut):
    pm = parent_map(p)
    for r, s, e, k in positioned(p):
        if k != 'del' and s < cut < e:
            t = r.find(W + 't')
            if t is None:
                return
            text = t.text or ''
            new = copy.deepcopy(r)
            set_text(t, text[:cut - s])
            set_text(new.find(W + 't'), text[cut - s:])
            parent = pm[r]
            parent.insert(list(parent).index(r) + 1, new)
            return


TOKEN = re.compile(r'\w+|\s+|[^\w\s]', re.U)


def diff_ops(a, b, modus):
    if a == b:
        return []
    if modus == 'ganz' or not a or not b:
        return [(0, len(a), 0, len(b))]
    ta, tb = TOKEN.findall(a), TOKEN.findall(b)
    oa, ob = [0], [0]
    for x in ta:
        oa.append(oa[-1] + len(x))
    for x in tb:
        ob.append(ob[-1] + len(x))
    ops = [[tag, oa[i1], oa[i2], ob[j1], ob[j2]]
           for tag, i1, i2, j1, j2 in
           difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes()]
    # kleine Gleich-Inseln (nur Leer-/Satzzeichen) zwischen Änderungen einschmelzen
    for i in range(1, len(ops) - 1):
        if ops[i][0] == 'equal' and ops[i - 1][0] != 'equal' and ops[i + 1][0] != 'equal' \
                and not re.search(r'\w', a[ops[i][1]:ops[i][2]]):
            ops[i][0] = 'replace'
    merged = []
    for op in ops:
        if merged and op[0] != 'equal' and merged[-1][0] != 'equal':
            merged[-1][2], merged[-1][4] = op[2], op[4]
        else:
            merged.append(list(op))
    return [(i1, i2, j1, j2) for tag, i1, i2, j1, j2 in merged if tag != 'equal']


def replace_span(p, s, e, neu, modus='wort'):
    explode(p)
    old = current_text(p)[s:e]
    ops = diff_ops(old, neu, modus)
    for cut in sorted({s, e} | {s + x for op in ops for x in op[:2]}):
        split_at(p, cut)
    pm = parent_map(p)
    segs = positioned(p)
    # von hinten nach vorn, damit frühere Positionen gültig bleiben
    for i1, i2, j1, j2 in reversed(ops):
        a0, a1, text = s + i1, s + i2, neu[j1:j2]
        in_range = [x for x in segs if x[3] != 'del' and a0 <= x[1] and x[2] <= a1 and x[2] > x[1]]
        if in_range:
            anchor = in_range[-1][0]
            base = in_range[0][0].find(W + 'rPr')
        else:
            prefix = [x for x in segs if (x[3] == 'del' and x[1] <= a0) or (x[3] != 'del' and x[2] <= a0)]
            anchor = prefix[-1][0] if prefix else None
            src = anchor if anchor is not None else (segs[0][0] if segs else None)
            base = src.find(W + 'rPr') if src is not None else para_mark_rpr(p)
        if text:
            nr = make_run(text, base)
            if anchor is not None:
                par = pm[anchor]
                par.insert(list(par).index(anchor) + 1, nr)
            else:
                ppr = p.find(W + 'pPr')
                p.insert(1 if ppr is not None and list(p)[0] is ppr else 0, nr)
        for r, _, _, k in in_range:
            if k == 'ins':
                pm[r].remove(r)
            else:
                mark_del(r)
    return old


# --------------------------------------------------------------------------- Suche

def as_list(x):
    if x is None:
        return []
    return x if isinstance(x, list) else [x]


def find_in_paras(texts, needle, start_p=0, start_c=0, nth=1, whole=False):
    needle = norm(needle)
    count = 0
    for pi in range(start_p, len(texts)):
        t = texts[pi]
        c0 = start_c if pi == start_p else 0
        if whole:
            st = t.strip()
            if st == needle.strip() and st and t.find(st) >= c0:
                count += 1
                if count == nth:
                    i = t.find(st)
                    return pi, i, i + len(st)
            continue
        i = t.find(needle, c0)
        while i >= 0:
            count += 1
            if count == nth:
                return pi, i, i + len(needle)
            i = t.find(needle, i + max(1, len(needle)))
    return None


def is_toc_entry(p):
    """Verzeichniseintrag (Hyperlink bzw. PAGEREF auf eine _Toc-Textmarke)."""
    for h in p.iter(W + 'hyperlink'):
        if (h.get(W + 'anchor') or '').startswith('_Toc'):
            return True
    return any('_Toc' in (it.text or '') for it in p.iter(W + 'instrText'))


def locate(paras, edit, key):
    texts = [current_text(p) for p in paras]
    # Anker nie im Inhaltsverzeichnis suchen, sonst landet die Suche im falschen Modul
    anchor_texts = ['' if is_toc_entry(p) else t for p, t in zip(paras, texts)]
    sp, sc = 0, 0
    for anchor in as_list(edit.get('nach')):
        hit = find_in_paras(anchor_texts, anchor, sp, sc)
        if hit is None:
            raise LookupError('Anker nicht gefunden: %r' % anchor)
        sp, sc = hit[0], hit[2]
    hit = find_in_paras(texts, edit[key], sp, sc, edit.get('vorkommen', 1),
                        edit.get('ganzer_absatz', False))
    if hit is None:
        raise LookupError('Text nicht gefunden: %r' % edit[key])
    return hit


def ancestor(pm, el, tag):
    while el in pm:
        el = pm[el]
        if el.tag == W + tag:
            return el
    return None


# --------------------------------------------------------------------------- Befehle

def body_of(d):
    return d.part('word/document.xml').find(W + 'body')


def has_tracking(d):
    for n in d.content_parts():
        root = d.part(n)
        for tag in ('ins', 'del', 'moveFrom', 'moveTo'):
            if root.find('.//' + W + tag) is not None:
                return True
    return False


def cmd_dump(args):
    d = Docx(args.inp)
    body = body_of(d)
    idx = {p: i for i, p in enumerate(body.iter(W + 'p'))}
    context = ''

    def emit(line, changed, ref):
        if not args.nur_aenderungen:
            print(line)
        elif changed:
            print('[#%s] %s' % (ref, line) + ('   ‹%s›' % context[:60] if context else ''))

    def blocks(parent):
        for el in parent:
            if el.tag in (W + 'p', W + 'tbl'):
                yield el
            elif el.tag in (W + 'sdt', W + 'sdtContent', W + 'customXml'):
                yield from blocks(el)

    for el in blocks(body):
        if el.tag == W + 'p':
            s = marked_text(el)
            if s.strip():
                emit(s, '{+' in s or '[-' in s, idx[el])
                if len(s) < 120 and '{+' not in s:
                    context = s.strip()
        elif el.tag == W + 'tbl':
            for tr in el.iter(W + 'tr'):
                cells = []
                for tc in tr.findall(W + 'tc'):
                    cells.append(' / '.join(x for x in (marked_text(p) for p in tc.iter(W + 'p')) if x.strip()))
                line = '| ' + ' | '.join(cells) + ' |'
                first = next(tr.iter(W + 'p'), None)
                emit(line, '{+' in line or '[-' in line, idx.get(first, '?'))
            if not args.nur_aenderungen:
                print()


def cmd_pruefen(args):
    d = Docx(args.inp)
    colors, n_ins, n_del, c_ins, c_del = {}, 0, 0, 0, 0
    black_strike, red_u, tracked = [], 0, 0
    for name in d.content_parts():
        root = d.part(name)
        for tag in ('ins', 'del', 'moveFrom', 'moveTo'):
            tracked += len(root.findall('.//' + W + tag))
        for p in root.iter(W + 'p'):
            prev = None
            for r, t, k in segments(p):
                if not t.strip():
                    prev = k
                    continue
                col = run_color(r)
                if is_red(col):
                    colors[col.upper()] = colors.get(col.upper(), 0) + 1
                    rp = r.find(W + 'rPr')
                    if rp is not None and rp.find(W + 'u') is not None \
                            and rp.find(W + 'u').get(W + 'val') != 'none':
                        red_u += 1
                elif run_struck(r):
                    black_strike.append(t.strip()[:40])
                if k != prev and k == 'ins':
                    n_ins += 1
                if k != prev and k == 'del':
                    n_del += 1
                c_ins += len(t) if k == 'ins' else 0
                c_del += len(t) if k == 'del' else 0
                prev = k
    settings = d.data.get('word/settings.xml', b'').decode('utf-8', 'ignore')
    comments = d.data.get('word/comments.xml', b'').decode('utf-8', 'ignore').count('<w:comment ')
    print('Einfügungen: %d Stellen, %d Zeichen' % (n_ins, c_ins))
    print('Löschungen:  %d Stellen, %d Zeichen' % (n_del, c_del))
    print('Rottöne:     %s' % (', '.join('#%s×%d' % kv for kv in sorted(colors.items())) or '–'))
    problems = 0
    if tracked:
        problems += 1
        print('FEHLER: %d Elemente Word-Änderungsnachverfolgung – erst "aus-nachverfolgung" ausführen.' % tracked)
    if '<w:trackRevisions' in settings:
        print('HINWEIS: Änderungsnachverfolgung ist in den Dokumenteinstellungen eingeschaltet.')
    odd = [c for c in colors if c != ROT]
    if odd:
        print('HINWEIS: abweichende Rottöne %s (Standard #%s).' % (', '.join('#' + c for c in odd), ROT))
    if black_strike:
        problems += 1
        print('FEHLER: %d durchgestrichene Stellen ohne Rot, z. B. %r' % (len(black_strike), black_strike[:3]))
    if red_u:
        print('HINWEIS: %d rote Stellen sind zusätzlich unterstrichen (Konvention: nur Rot).' % red_u)
    if comments:
        print('HINWEIS: %d Kommentare enthalten – vor Einreichung ggf. entfernen.' % comments)
    if not problems:
        print('OK: keine Konventionsverstöße gefunden.')
    return 1 if problems else 0


def cmd_anwenden(args):
    d = Docx(args.inp)
    if has_tracking(d):
        sys.exit('Dokument enthält Word-Änderungsnachverfolgung – zuerst "aus-nachverfolgung" ausführen.')
    with open(args.edits, encoding='utf-8') as f:
        edits = json.load(f)
    body = body_of(d)
    failed = 0
    for n, edit in enumerate(edits, 1):
        paras = list(body.iter(W + 'p'))
        try:
            if 'alt' in edit:
                pi, s, e = locate(paras, edit, 'alt')
                old = replace_span(paras[pi], s, e, edit.get('neu', ''), edit.get('modus', 'wort'))
                msg = '%r -> %r' % (old[:50], edit.get('neu', '')[:50])
            elif 'absatz_nach' in edit:
                pi, _, _ = locate(paras, edit, 'absatz_nach')
                anchor = paras[pi]
                pm = parent_map(body)
                parent = pm[anchor]
                pos = list(parent).index(anchor)
                for k, text in enumerate(as_list(edit['neu'])):
                    np_ = ET.Element(W + 'p')
                    ppr = anchor.find(W + 'pPr')
                    if ppr is not None:
                        ppr = copy.deepcopy(ppr)
                        drop_rpr(ppr, 'sectPr', 'pPrChange')
                        drop_rpr(ppr.find(W + 'rPr'), 'ins', 'del')
                        np_.append(ppr)
                    np_.append(make_run(text, first_rpr(anchor)))
                    parent.insert(pos + 1 + k, np_)
                msg = '%d Absatz/Absätze eingefügt' % len(as_list(edit['neu']))
            elif 'absatz_loeschen' in edit:
                pi, _, _ = locate(paras, edit, 'absatz_loeschen')
                t = current_text(paras[pi])
                replace_span(paras[pi], 0, len(t), '', 'ganz')
                msg = 'Absatz gestrichen: %r' % t[:50]
            elif 'zeile_nach' in edit or 'zeile_loeschen' in edit:
                key = 'zeile_nach' if 'zeile_nach' in edit else 'zeile_loeschen'
                pi, _, _ = locate(paras, edit, key)
                pm = parent_map(body)
                tr = ancestor(pm, paras[pi], 'tr')
                if tr is None:
                    raise LookupError('Anker liegt nicht in einer Tabellenzeile: %r' % edit[key])
                if key == 'zeile_loeschen':
                    for p in tr.iter(W + 'p'):
                        t = current_text(p)
                        if t:
                            replace_span(p, 0, len(t), '', 'ganz')
                    msg = 'Zeile gestrichen'
                else:
                    # Kopie würde vMerge übernehmen und die Tabellenstruktur verändern
                    if any(tc.find(W + 'tcPr/' + W + 'vMerge') is not None
                           for tc in tr.findall(W + 'tc')):
                        raise ValueError('Ankerzeile enthält vertikal verbundene Zellen; '
                                         'Zeile bitte manuell in Word einfügen: %r' % edit[key])
                    new = copy.deepcopy(tr)
                    trpr = new.find(W + 'trPr')
                    drop_rpr(trpr, 'ins', 'del', 'trPrChange')
                    cells = as_list(edit.get('zellen'))
                    for ci, tc in enumerate(new.findall(W + 'tc')):
                        ps = tc.findall(W + 'p')
                        for extra in ps[1:]:
                            tc.remove(extra)
                        p = ps[0]
                        base = first_rpr(p)
                        base = copy.deepcopy(base) if base is not None else None
                        for ch in list(p):
                            if ch.tag != W + 'pPr':
                                p.remove(ch)
                        text = str(cells[ci]) if ci < len(cells) else ''
                        if text:
                            p.append(make_run(text, base))
                    parent = pm[tr]
                    parent.insert(list(parent).index(tr) + 1, new)
                    msg = 'Zeile eingefügt: %r' % cells[:3]
            else:
                raise ValueError('Unbekannter Änderungstyp: %r' % sorted(edit))
            print('OK   %2d: %s' % (n, msg))
        except (LookupError, ValueError) as ex:
            failed += 1
            print('FEHL %2d: %s' % (n, ex))
    d.save(args.out)
    print('Gespeichert: %s (%d von %d Änderungen fehlgeschlagen)' % (args.out, failed, len(edits)))
    return 1 if failed else 0


def unwrap(pm, el):
    parent = pm[el]
    idx = list(parent).index(el)
    parent.remove(el)
    for k, ch in enumerate(list(el)):
        parent.insert(idx + k, ch)
        pm[ch] = parent


def cmd_aus_nachverfolgung(args):
    d = Docx(args.inp)
    stats = {'ins': 0, 'del': 0}
    for name in d.content_parts():
        root = d.part(name)
        pm = parent_map(root)
        for tag in TRACK_FORMAT_TAGS:
            for el in list(root.iter(W + tag)):
                pm[el].remove(el)
        # erst Löschungen (inkl. eingefügt-und-wieder-gelöscht), dann Einfügungen
        for tag, kind in (('del', 'del'), ('moveFrom', 'del'), ('ins', 'ins'), ('moveTo', 'ins')):
            for el in list(root.iter(W + tag)):
                if el not in pm:
                    continue
                parent = pm[el]
                if parent.tag == W + 'rPr':          # Absatzmarke
                    parent.remove(el)
                    continue
                if parent.tag == W + 'trPr':         # ganze Tabellenzeile
                    parent.remove(el)
                    tr = pm[parent]
                    for r in tr.iter(W + 'r'):
                        if kind == 'del':
                            for t in r.iter(W + 'delText'):
                                t.tag = W + 't'
                        (mark_del if kind == 'del' else mark_ins)(r)
                    stats[kind] += 1
                    continue
                if kind == 'del' and (ancestor(pm, el, 'ins') is not None
                                      or ancestor(pm, el, 'moveTo') is not None):
                    parent.remove(el)                # eingefügt und wieder gelöscht
                    continue
                for r in el.iter(W + 'r'):
                    for t in list(r.iter(W + 'delText')):
                        t.tag = W + 't'
                    for t in list(r.iter(W + 'delInstrText')):
                        t.tag = W + 'instrText'
                    (mark_del if kind == 'del' else mark_ins)(r)
                unwrap(pm, el)
                stats[kind] += 1
    if 'word/settings.xml' in d.data:
        s = d.part('word/settings.xml')
        for el in s.findall(W + 'trackRevisions'):
            s.remove(el)
    d.save(args.out)
    print('Umgewandelt: %d Einfügungen, %d Löschungen -> %s' % (stats['ins'], stats['del'], args.out))


def resolve(args, keep):
    d = Docx(args.inp)
    if has_tracking(d):
        sys.exit('Dokument enthält Word-Änderungsnachverfolgung – zuerst "aus-nachverfolgung" ausführen.')
    for name in d.content_parts():
        root = d.part(name)
        pm = parent_map(root)
        had_text = {el: bool(''.join(run_text(r) for r in el.iter(W + 'r')).strip())
                    for el in list(root.iter(W + 'p')) + list(root.iter(W + 'tr'))}
        for p in root.iter(W + 'p'):
            for r in list(runs_of(p)):
                k = run_kind(r)
                if k == 'norm':
                    continue
                if (keep == 'neu') == (k == 'del'):
                    pm[r].remove(r)
                else:
                    unmark(r)
        for tr in list(root.iter(W + 'tr')):
            if had_text[tr] and not ''.join(run_text(r) for r in tr.iter(W + 'r')).strip():
                tbl = pm[tr]
                tbl.remove(tr)
                if tbl.find(W + 'tr') is None and tbl in pm:
                    pm[tbl].remove(tbl)
        for p in list(root.iter(W + 'p')):
            if p not in pm or not had_text.get(p):
                continue
            if ''.join(run_text(r) for r in p.iter(W + 'r')).strip():
                continue
            if p.find('.//' + W + 'sectPr') is not None or p.find('.//' + W + 'drawing') is not None:
                continue
            parent = pm[p]
            if parent.tag == W + 'tc' and len(parent.findall(W + 'p')) == 1:
                continue
            # Kopf-/Fußzeile, Fußnote, Textfeld usw. brauchen mind. ein Blockelement
            if sum(1 for ch in parent if ch.tag in (W + 'p', W + 'tbl')) == 1:
                continue
            parent.remove(p)
    d.save(args.out)
    print('Gespeichert: %s' % args.out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('dump')
    s.add_argument('inp')
    s.add_argument('--nur-aenderungen', action='store_true')
    s = sub.add_parser('pruefen')
    s.add_argument('inp')
    s = sub.add_parser('anwenden')
    s.add_argument('inp'); s.add_argument('edits'); s.add_argument('out')
    for name in ('aus-nachverfolgung', 'lesefassung', 'altfassung'):
        s = sub.add_parser(name)
        s.add_argument('inp'); s.add_argument('out')
    args = ap.parse_args()
    if getattr(args, 'out', None) and args.out == args.inp:
        sys.exit('Ausgabedatei darf nicht die Eingabedatei sein.')
    handlers = {'dump': cmd_dump, 'pruefen': cmd_pruefen, 'anwenden': cmd_anwenden,
                'aus-nachverfolgung': cmd_aus_nachverfolgung,
                'lesefassung': lambda a: resolve(a, 'neu'), 'altfassung': lambda a: resolve(a, 'alt')}
    sys.exit(handlers[args.cmd](args) or 0)


if __name__ == '__main__':
    main()
