#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""J2B Couverture — correctif ciblé du 21/12/2026.

Fichier Python livré en TXT. Ne pas coller dans index.html.
Depuis la racine d'une copie locale du dépôt j2bcouverture-del/j2b-couverture :
  python3 /chemin/J2B_correctif_bandeaux_simulateur.txt           # aperçu seul
  python3 /chemin/J2B_correctif_bandeaux_simulateur.txt --apply   # fichiers locaux
  python3 j2b_layout_fix.py --check                     # contrôle
  git diff --stat
  git diff

Sur une branche de travail, jamais directement sur main. Aucun commit/push
n'est effectué par ce programme. Le fichier j2b_layout_fix.py est
installé par --apply, pour les contrôles GitHub Actions en lecture seule.

Périmètre : doublons d'en-tête, logo, accès au simulateur, prévention des
régressions. Aucun changement de SEO technique, NTFY, GA4, Google Ads,
formulaires, cookies, contenu commercial ou moteur du simulateur.
Les CTA téléphoniques dans les sections commerciales sont conservés.
"""
import argparse
import re
import sys
from pathlib import Path
from html.parser import HTMLParser

DOMAIN = 'j2b-couverture.fr'
SIM = 'simulateur-couleur-toiture.html'
CONTACT_END = '<!-- J2B CONTACT GLOBAL END -->'
LOGO_END = '<!-- J2B LOGO HOME END -->'
FIXE = 'tel:+33372760060'
MOBILE = 'tel:+33601462612'
LINK = '<a href="./simulateur-couleur-toiture.html">Simulateur couleur toiture</a>'
SCRIPT = Path('j2b_layout_fix.py')
OLD_TOP = {
    'couvreur-toul.html', 'couvreur-nancy.html', 'reparation-fuite-toiture.html',
    'renovation-toiture.html', 'zinguerie.html', 'gouttieres.html',
    'demoussage-toiture.html', 'etancheite-toiture.html',
}
OLD_LOGO = OLD_TOP - {'etancheite-toiture.html'}
LEGAL = {'mentions-legales.html', 'politique-confidentialite.html'}
EXPECTED = {
    'index.html', SIM, 'avis-clients.html', 'contact.html',
    'couvreur-dommartin-les-toul.html', 'couvreur-ecrouves.html',
    'couvreur-gondreville.html', 'couvreur-liverdun.html',
    'couvreur-meurthe-et-moselle.html', 'couvreur-nancy.html', 'couvreur-toul.html',
    'degats-tempete-toiture.html', 'demoussage-toiture.html', 'diagnostic-toiture.html',
    'entretien-toiture.html', 'etancheite-toiture.html', 'faitage-arretiers.html',
    'faq-toiture.html', 'gouttieres.html', 'habillage-rives-sous-face.html',
    'isolation-toiture.html', 'realisations.html', 'renovation-toiture.html',
    'reparation-fuite-toiture.html', 'reparer-ou-refaire-toiture.html',
    'traitement-charpente.html', 'urgence-toiture.html', 'zinguerie.html',
    'prestations-par-ville.html', *LEGAL,
}

# Les motifs sont volontairement limités aux structures observées dans main.
# Ils ne suppriment ni les CTA du hero ni les liens du pied de page.
TOP = re.compile(
    r'^\s*<div\s+class=["\']top["\']\s*>\s*'
    r'<div\s+class=["\']container["\']\s*>\s*'
    r'<a\b(?=[^>]*href=["\']tel:\+33372760060["\'])[^>]*>[^<]*</a>\s*'
    r'<a\b(?=[^>]*href=["\']tel:\+33601462612["\'])[^>]*>[^<]*</a>\s*'
    r'</div>\s*</div>', re.I | re.S)
LOGO = re.compile(
    r'^\s*<div\s+class=["\'](?:logo|logoBar)["\']\s*>\s*'
    r'<a\b(?=[^>]*href=["\']\./["\'])[^>]*>\s*'
    r'<img\b(?=[^>]*src=["\']\./logo-temp\.png(?:\?[^"\']*)?["\'])[^>]*>\s*'
    r'</a>\s*</div>', re.I | re.S)
LEGAL_HEADER = re.compile(r'^\s*<header\s+class=["\']top["\']\s*>[\s\S]*?</header>', re.I)
LEGAL_LOGO = re.compile(
    r'<a\b(?=[^>]*href=["\']\./["\'])[^>]*>\s*'
    r'<img\b(?=[^>]*src=["\']\./logo-temp\.png(?:\?[^"\']*)?["\'])[^>]*>\s*</a>', re.I | re.S)
FOOTER = re.compile(r'<footer\b[^>]*>[\s\S]*?</footer\s*>', re.I)
MENU = re.compile(r'<div\b(?=[^>]*\bid=["\']menuPanel["\'])[^>]*>[\s\S]*?</div\s*>', re.I)

class Scan(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.before_h1 = True
        self.top_classes = []
        self.top_logos = 0
        self.links = []
        self.ids = []
        self.h1 = 0
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'h1':
            self.h1 += 1
            self.before_h1 = False
        if self.before_h1:
            self.top_classes.extend((a.get('class') or '').split())
            if tag == 'img' and re.search(r'(?:^|/)logo-temp\.png(?:\?|$)', a.get('src') or ''):
                self.top_logos += 1
        if tag == 'a' and a.get('href'):
            self.links.append(a['href'])
        if a.get('id'):
            self.ids.append(a['id'])

    handle_startendtag = handle_starttag


def has_sim(html):
    return any(h.split('#', 1)[0].split('?', 1)[0].rstrip('/').endswith('/' + SIM)
               or h == SIM for h in Scan(html).links)


def one(pattern, text, label):
    matches = list(pattern.finditer(text))
    if len(matches) != 1:
        raise ValueError(f'{label}: attendu 1 bloc, trouvé {len(matches)}')
    return matches[0]


def replace_span(text, m, value):
    return text[:m.start()] + value + text[m.end():]


def correct(name, text):
    original = text
    if name == 'index.html':
        m = one(MENU, text, 'menu principal')
        if not has_sim(m.group()):
            block = m.group()
            anchor = re.search(r'<a\b[^>]*href=["\']\./contact\.html["\'][^>]*>', block, re.I)
            if not anchor:
                raise ValueError('lien contact du menu introuvable')
            block = block[:anchor.start()] + '<a href="./' + SIM + '">🎨 Simulateur couleur toiture</a>\n          ' + block[anchor.start():]
            text = replace_span(text, m, block)
    else:
        if text.count(CONTACT_END) != 1 or text.count(LOGO_END) != 1:
            raise ValueError('marqueurs globaux manquants ou multiples ; intervention manuelle requise')
        # Uniquement après le logo global, avant le contenu principal.
        pos = text.index(LOGO_END) + len(LOGO_END)
        prefix, tail = text[:pos], text[pos:]
        if name in OLD_TOP:
            tail = TOP.sub('\n', tail, count=1)
        if name in OLD_LOGO or name == 'prestations-par-ville.html':
            tail = LOGO.sub('\n', tail, count=1)
        if name in LEGAL:
            m = LEGAL_HEADER.match(tail)
            if not m:
                raise ValueError('en-tête légal inattendu ; ne pas supprimer à l’aveugle')
            header = LEGAL_LOGO.sub('', m.group(), count=1)
            if header != m.group():
                header = re.sub(r'(?m)^[ \t]+\r?\n', '', header)
            tail = replace_span(tail, m, header)
        text = prefix + tail

    # Rétablir l'accès au simulateur sur les pages commerciales qui ne l'ont
    # plus. Les pages légales gardent leur navigation spécialisée.
    if name not in LEGAL:
        m = one(FOOTER, text, 'pied de page')
        block = m.group()
        if not has_sim(block):
            if name == 'index.html':
                anchor = re.search(r'<a\b[^>]*href=["\']\./faq-toiture\.html["\'][^>]*>', block, re.I)
                if not anchor:
                    raise ValueError('lien FAQ du footer introuvable')
                block = block[:anchor.start()] + LINK + '\n          ' + block[anchor.start():]
            elif re.search(r'</div>\s*</footer\s*>$', block, re.I):
                end = re.search(r'</div>\s*</footer\s*>$', block, re.I)
                block = block[:end.start()] + '<p>' + LINK + '</p>' + block[end.start():]
            else:
                block = re.sub(r'</footer\s*>$', ' · ' + LINK + '\n</footer>', block, flags=re.I)
            text = replace_span(text, m, block)

    validate(name, text)
    # Ne pas modifier les balises SEO ou les scripts existants, même par erreur.
    for pattern in (r'<head\b[^>]*>[\s\S]*?</head\s*>',
                    r'<script\b[^>]*>[\s\S]*?</script\s*>',
                    r'<h1\b[^>]*>[\s\S]*?</h1\s*>',
                    r'<form\b[^>]*>[\s\S]*?</form\s*>'):
        if re.findall(pattern, original, re.I) != re.findall(pattern, text, re.I):
            raise ValueError('une zone protégée a changé ; arrêt')
    return text


def validate(name, text):
    s = Scan(text)
    if s.h1 != 1:
        raise ValueError(f'H1 inattendu : {s.h1}')
    if s.top_logos != 1:
        raise ValueError(f'logos avant le H1 : {s.top_logos}, attendu 1')
    expected_class = 'topContact' if name == 'index.html' else 'j2b-contact-global'
    if s.top_classes.count(expected_class) != 1:
        raise ValueError(f'bandeau {expected_class} absent ou dupliqué')
    if name != 'index.html':
        if s.top_classes.count('j2b-logo-home') != 1:
            raise ValueError('logo global absent ou dupliqué')
        for c in ('logo', 'logoBar', 'j2b-global-header', 'phones'):
            if c in s.top_classes:
                raise ValueError(f'ancien bloc {c} encore présent')
        if name not in LEGAL and 'top' in s.top_classes:
            raise ValueError('ancien bandeau top encore présent')
        start = text.index('<!-- J2B CONTACT GLOBAL START -->')
        end = text.index(CONTACT_END)
        band = Scan(text[start:end])
    else:
        # Le bandeau propre à l'accueil doit rester inchangé.
        band = Scan(text[:text.index('<header>')])
        if not has_sim(one(MENU, text, 'menu').group()):
            raise ValueError('simulateur absent du menu')
    if band.links.count(FIXE) != 1 or band.links.count(MOBILE) != 1:
        raise ValueError('coordonnées du bandeau incorrectes ou dupliquées')
    if name not in LEGAL and not has_sim(one(FOOTER, text, 'footer').group()):
        raise ValueError('simulateur absent du footer')


WORKFLOWS = {
    'sync-telephones.yml': ('Synchroniser les téléphones J2B Toul', 'LEGACY_PHONES'),
    'uniform-pages.yml': ('Uniformiser les pages J2B Toul', 'LOGO_BLOCK'),
    'add-j2b-global-header.yml': ('Add J2B global header', 'j2b-global-header'),
}


def workflow(name):
    # Un seul contrôle automatique. Les deux anciens points d'entrée restent
    # disponibles manuellement, mais aucun ne réécrit ou ne pousse des pages.
    triggers = ('  pull_request:\n  push:\n    branches: [main]\n'
                '    paths:\n      - "**/*.html"\n      - "j2b_layout_fix.py"\n'
                '      - ".github/workflows/*.yml"\n') if name == 'uniform-pages.yml' else ''
    return ('name: J2B - ' + ('Contrôle des bandeaux' if name == 'uniform-pages.yml' else
            'Vérification manuelle ' + name.removesuffix('.yml')) + '\n\n'
            'on:\n  workflow_dispatch:\n' + triggers + '\n'
            'permissions:\n  contents: read\n\n'
            'jobs:\n  verify-layout:\n    runs-on: ubuntu-latest\n'
            '    steps:\n      - uses: actions/checkout@v4\n'
            '        with:\n          persist-credentials: false\n'
            '      - name: Vérifier sans réécrire\n'
            '        run: python3 j2b_layout_fix.py --check\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    modes = ap.add_mutually_exclusive_group()
    modes.add_argument('--apply', action='store_true')
    modes.add_argument('--check', action='store_true')
    args = ap.parse_args()
    root = Path.cwd()
    if not (root / 'CNAME').is_file() or (root / 'CNAME').read_text().strip() != DOMAIN:
        sys.exit('Arrêt : exécuter à la racine du dépôt Toul (CNAME attendu : ' + DOMAIN + ').')
    missing = sorted(n for n in EXPECTED if not (root / n).is_file())
    if missing:
        sys.exit('Arrêt : pages attendues absentes : ' + ', '.join(missing))
    changes = {}
    errors = []
    count = 0
    for p in sorted(root.glob('*.html')):
        old = p.read_bytes().decode('utf-8')
        if old.lstrip().startswith('google-site-verification:') or not re.search(r'<body\b', old, re.I):
            continue
        count += 1
        try:
            new = correct(p.name, old)
            if new != old:
                changes[p] = new.encode('utf-8')
        except Exception as e:
            errors.append(f'{p.name}: {e}')
    for n, (old_name, marker) in WORKFLOWS.items():
        p = root / '.github/workflows' / n
        if not p.is_file():
            errors.append(f'{n}: workflow absent')
            continue
        old = p.read_bytes().decode('utf-8')
        new = workflow(n)
        if old != new:
            if old_name not in old or marker not in old or 'git push' not in old:
                errors.append(f'{n}: version inattendue, vérifier manuellement')
            else:
                changes[p] = new.encode('utf-8')
    installed = root / SCRIPT
    source = Path(__file__).read_bytes()
    if not installed.exists() or installed.read_bytes() != source:
        changes[installed] = source
    if errors:
        print('\n'.join('ERREUR: ' + e for e in errors))
        sys.exit('Arrêt sans écriture. Corriger les écarts avant de relancer.')
    print(f'{count} pages HTML contrôlées ; {len(changes)} fichiers à modifier.')
    for p in changes:
        print(' -', p.relative_to(root))
    if args.check:
        sys.exit(1 if changes else 0)
    if args.apply:
        for p, content in changes.items():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(content)
        print('Correctif local appliqué. Relancer --check puis inspecter git diff.')
    else:
        print('Aperçu uniquement : aucun fichier modifié.')


if __name__ == '__main__':
    main()
