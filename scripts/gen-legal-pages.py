# -*- coding: utf-8 -*-
"""Pages légales types d'un site de la trame : confidentialité, cookies, mentions légales / CGU.

Usage (dans le dossier du site, ou en donnant son chemin) :
    python3 scripts/gen-legal-pages.py .            # écrit les pages
    python3 scripts/gen-legal-pages.py . --dry-run  # montre ce qui serait écrit
    python3 scripts/gen-legal-pages.py . --force    # écrit même si GA4_ID est vide
    python3 scripts/gen-legal-pages.py . --layout   # remplace aussi, dans src/layouts/BaseLayout.astro,
                                                    # le bloc GA4 par celui de la trame (reste du layout gardé)

Décision de l'éditeur du 2026-10-17 (RECETTE §15.6) : Google Analytics 4 normal, AVEC
cookies, SANS bandeau, sur tous les sites ; Clarity reste sans cookie ; aucune publicité.
Les pages doivent alors dire vrai :
  - cookies _ga et _ga_<ID> : 13 mois au plus (390 jours, cookie_expires = 33 696 000 s,
    cookie_update = false dans BaseLayout.astro), au lieu des 2 ans par défaut de Google
    (référence des cookies Google : business.safety.google/adscookies) — recommandation
    CNIL (cnil.fr, « Cookies : solutions pour les outils de mesure d'audience ») : 13 mois,
    sans prolongation automatique à chaque visite ;
  - finalité : mesure d'audience ; IP non enregistrée par GA4 (support.google.com/analytics/
    answer/2763052) ; aucune publicité, aucun partage publicitaire ;
  - fournisseur : Google Ireland Limited, Gordon House, Barrow Street, Dublin 4, Irlande ;
  - transfert : Google LLC (États-Unis), EU–U.S. Data Privacy Framework + clauses types ;
  - conservation côté GA : 14 mois (réglage posé par seo-platform/scripts/create-ga4.ts ;
    options GA4 : 2 ou 14 mois, support.google.com/analytics/answer/7667196) ;
  - opposition : réglages du navigateur et module tools.google.com/dlpage/gaoptout ;
  - base juridique : intérêt légitime (art. 6-1 f RGPD) et l'équivalent local (nLPD/revDSG
    pour la Suisse, UK GDPR, LPRPDE/PIPEDA, APP 3, IPP 1, PDPA…). Jamais « consentement »,
    jamais de bandeau ni de choix proposé : il n'y en a pas.

Les pages rendent les deux états à la construction ({GA4_ID ? … : …}, {CLARITY_ID && …}) :
elles restent exactes si GA4_ID ou CLARITY_ID changent.

Ce qui est écrit, pour chaque langue gérée (fr, en, de, es, nl ; variantes fr-FR, fr-BE,
fr-CH, fr-LU, fr-CA, de-DE, de-AT, de-CH, en-GB, en-IE, en-CA, en-AU, en-NZ, en-SG, en-US,
es-ES, nl-NL, nl-BE, et la variante européenne par défaut) :
  - confidentialité et cookies : page réécrite en entier. Un passage propre au site se garde
    entre {/* site:debut */} et {/* site:fin */} : il est reporté tel quel avant « Vos droits » ;
  - mentions légales / CGU : si la page existe, seule sa section « Données personnelles »
    (ou « Cookies et données », « Personal data », « Datenschutz »…) est remplacée — le reste,
    propre au site, est gardé ; sinon une page type est écrite.
Les chemins viennent de src/i18n/routes.ts (routes « privacy », « cookies », « terms »), la
région de LANG_TAGS (site-config.ts). 2026-11-27 : it, sv, nb, da, fi, ko ajoutés (mêmes faits, à relire par un
juriste natif) ; la LSSI-CE n'est citée que pour es-ES ; sans GA4_ID, les pages absentes ou déjà générées sont
écrites (une page écrite à la main est gardée, sauf --force). Une langue non gérée (pt, pl, el, tr, id…)
est signalée : ses pages se rédigent à la main sur le modèle français, avec les mêmes faits.
2026-11-27 (D4, tramitecalc.com : aviso legal corrigé à la main récrit) : une page qui porte le marqueur
« page relue à la main : ne pas régénérer » n'est jamais récrite, même avec --force (retirer le marqueur pour la régénérer).
Turc et indonésien (2026-10-28) : non générés à dessein. Avec GA4, la KVKK (loi n° 6698, art. 9 :
transfert à l'étranger par clauses types notifiées à l'Autorité) et l'UU PDP (loi n° 27/2022,
art. 56) demandent des faits que l'éditeur doit établir avant qu'un texte type puisse les affirmer.
Arabe (asaar*, 2026-12-06) : non généré non plus, pour la même raison. Les lois du Golfe (PDPL saoudienne, décret-loi
fédéral 45/2021 des Émirats, loi koweïtienne, qatarie…) encadrent chacune le transfert à l'étranger à leur façon ; un
texte type ne peut pas les affirmer sans ces faits. Les pages arabes se rédigent à la main (modèle : asaarkhaleej.com).

Contrôle ensuite : npm run check (check-cookies.py vérifie GA4, consentement par défaut et
pages légales). L'ancienne version (7 sites de la vague du 2026-10-05) est dans
_trame/legacy/gen-legal-pages-7sites-2026-10-06.py.
"""
import os
import re
import sys

ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
DRY = '--dry-run' in sys.argv
FORCE = '--force' in sys.argv
LAYOUT = '--layout' in sys.argv
RELUE = 'page relue à la main : ne pas régénérer'
TRAME_LAYOUT = os.path.expanduser('~/Documents/GitHub/_trame/_template/src/layouts/BaseLayout.astro')
SITE = os.path.abspath(ARGS[0] if ARGS else '.')

GA_OPTOUT = 'https://tools.google.com/dlpage/gaoptout'
GOOGLE_IE = 'Google Ireland Limited, Gordon House, Barrow Street, Dublin 4'
MS_IE = 'Microsoft Ireland Operations Limited, One Microsoft Place, South County Business Park, Leopardstown, Dublin 18'
ID = "{GA4_ID.replace('G-', '')}"
EXT = 'rel="nofollow noopener" target="_blank"'
MAIL = '<a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>'


# --------------------------------------------------------------------------- #
# Lecture du site
# --------------------------------------------------------------------------- #
def lire(rel):
    p = os.path.join(SITE, rel)
    return open(p, encoding='utf-8').read() if os.path.isfile(p) else ''


def config():
    sc = lire('src/data/site-config.ts')
    if not sc:
        sys.exit(f'gen-legal-pages : pas de src/data/site-config.ts dans {SITE}')
    ga = re.search(r"export const GA4_ID\s*(?::\s*string\s*)?=\s*'([^']*)'", sc)
    tags = re.search(r'export const LANG_TAGS[^=]*=\s*(\{[^}]*\})', sc)
    lang_tags = dict(re.findall(r'"([a-z]{2})"\s*:\s*"([^"]+)"', tags.group(1))) if tags else {}
    lang_tags.update(dict(re.findall(r"'([a-z]{2})'\s*:\s*'([^']+)'", tags.group(1))) if tags else {})
    return (ga.group(1) if ga else ''), lang_tags


def routes():
    """{(id, lang): '/xx/slug/'} pour privacy, cookies, terms, et la liste LOCALES."""
    rt = lire('src/i18n/routes.ts')
    if not rt:
        sys.exit(f'gen-legal-pages : pas de src/i18n/routes.ts dans {SITE}')
    m = re.search(r'LOCALES\s*=\s*\[([^\]]*)\]', rt)
    locales = re.findall(r"'([a-z]{2})'", m.group(1)) if m else []
    out = {}
    # Fabrique de routes : const R = (id: string, fr: string, en: string, noindex = false) => ({ id,
    # paths: { fr: `/fr/${fr}/`, en: `/en/${en}/` } … }) ou, en raccourci, paths: { fr, nl } (chemins entiers).
    rdef = re.search(r'const (\w+)\s*=\s*\(\s*id\s*:\s*string\s*,\s*([^)]*?)\)[^\n]*', rt)
    fab, params, tpl = None, [], {}
    if rdef:
        fab = rdef.group(1)
        params = [p.split(':')[0].strip() for p in rdef.group(2).split(',') if p.strip() and 'noindex' not in p]
        tpl = dict(re.findall(r'\b([a-z]{2})\s*:\s*`([^`]*)`', rdef.group(0)))
        po = re.search(r'paths\s*:\s*\{([^}`]*)\}', rdef.group(0))
        if not tpl and po:
            tpl = {k: '${' + k + '}' for k in re.findall(r'\b([a-z]{2})\b', po.group(1))}
    for rid in ('privacy', 'cookies', 'terms'):
        lit = re.search(r"\{\s*id\s*:\s*'" + rid + r"'\s*,\s*paths\s*:\s*\{([^}]*)\}", rt)
        if lit:
            for lg, p in re.findall(r"([a-z]{2})\s*:\s*['`]([^'`]+)['`]", lit.group(1)):
                out[rid, lg] = p
            continue
        call = re.search(r"\b" + re.escape(fab or 'R') + r"\(\s*'" + rid + r"'\s*,([^)]*)\)", rt)
        if call and params:
            args = re.findall(r"'([^']*)'", call.group(1))
            vals = dict(zip(params, args))
            for lg, t in tpl.items():
                p = t
                for k, v in vals.items():
                    p = p.replace('${' + k + '}', v)
                if '${' not in p:
                    out[rid, lg] = p
    return locales, out


def fichier(chemin):
    base = os.path.join(SITE, 'src/pages', chemin.strip('/'))
    return base + '/index.astro' if os.path.isfile(base + '/index.astro') else base + '.astro'


# --------------------------------------------------------------------------- #
# Variantes juridiques par région (code pays de LANG_TAGS)
# loi : lois citées en tête de la confidentialité ; base : équivalent local de l'art. 6-1 f ;
# aut : autorité locale ajoutée à celle de LEGAL.supervisoryAuthority.
# --------------------------------------------------------------------------- #
REG = {
    'fr': {
        'FR': dict(loi=' et à la loi n° 78-17 du 6 janvier 1978 modifiée', base='', aut=''),
        'BE': dict(loi=' et à la loi belge du 30 juillet 2018 relative à la protection des personnes physiques à l’égard des traitements de données à caractère personnel',
                   base='', aut=' En Belgique, vous pouvez aussi saisir l’Autorité de protection des données (APD).'),
        'LU': dict(loi=' et à la loi luxembourgeoise du 1er août 2018 portant organisation de la CNPD', base='',
                   aut=' Au Luxembourg, vous pouvez aussi saisir la Commission nationale pour la protection des données (CNPD).'),
        'CH': dict(loi=' et, pour les visiteurs en Suisse, à la loi fédérale sur la protection des données (nLPD)',
                   base=' et art. 31, al. 1, nLPD, intérêt prépondérant',
                   aut=' En Suisse, vous pouvez aussi vous adresser au Préposé fédéral à la protection des données et à la transparence (PFPDT).'),
        'CA': dict(loi=' et, pour les visiteurs au Canada, à la Loi sur la protection des renseignements personnels et les documents électroniques (LPRPDE) et, au Québec, à la Loi sur la protection des renseignements personnels dans le secteur privé',
                   base=' ; au Canada, art. 5(3) de la LPRPDE, fins qu’une personne raisonnable estimerait acceptables dans les circonstances',
                   aut=' Au Québec, vous pouvez aussi vous adresser à la Commission d’accès à l’information.'),
        '': dict(loi='', base='', aut=''),
    },
    'en': {
        'GB': dict(loi=', the UK GDPR and the Data Protection Act 2018', base=' and Article 6(1)(f) UK GDPR',
                   aut=' In the United Kingdom you may also complain to the Information Commissioner’s Office (ICO).'),
        'IE': dict(loi=' and the Irish Data Protection Act 2018', base='',
                   aut=' In Ireland you may also complain to the Data Protection Commission.'),
        'CA': dict(loi=' and, for visitors in Canada, the Personal Information Protection and Electronic Documents Act (PIPEDA)',
                   base='; in Canada, section 5(3) of PIPEDA, purposes a reasonable person would consider appropriate in the circumstances',
                   aut=' In Quebec you may also contact the Commission d’accès à l’information.'),
        'AU': dict(loi=' and, for visitors in Australia, the Privacy Act 1988 and the Australian Privacy Principles',
                   base='; in Australia, Australian Privacy Principle 3, collection reasonably necessary for our activities',
                   aut=' In Australia you may also complain to the Office of the Australian Information Commissioner (OAIC).'),
        'NZ': dict(loi=' and, for visitors in New Zealand, the Privacy Act 2020', base='; in New Zealand, Information Privacy Principle 1 of the Privacy Act 2020, collection for a lawful purpose connected with our activities',
                   aut=' In New Zealand you may also complain to the Office of the Privacy Commissioner.'),
        'SG': dict(loi=' and, for visitors in Singapore, the Personal Data Protection Act 2012 (PDPA)',
                   base='; in Singapore, the legitimate interests exception of the PDPA, First Schedule, Part 3',
                   aut=' In Singapore you may also contact the Personal Data Protection Commission (PDPC).'),
        'US': dict(loi='; for visitors in the United States, no personal information is sold or shared within the meaning of the California Consumer Privacy Act (CCPA/CPRA)',
                   base='; for visitors in the United States, no personal information is sold or shared within the meaning of the CCPA/CPRA',
                   aut=''),
        'CH': dict(loi=' and, for visitors in Switzerland, the Swiss Federal Act on Data Protection (revFADP)',
                   base=' and Article 31(1) revFADP, overriding interest',
                   aut=' In Switzerland you may also contact the Federal Data Protection and Information Commissioner (FDPIC).'),
        '': dict(loi='', base='', aut=''),
    },
    'de': {
        'DE': dict(loi=' und des Bundesdatenschutzgesetzes (BDSG)', base='', aut=''),
        'AT': dict(loi=' und des österreichischen Datenschutzgesetzes (DSG)', base='',
                   aut=' In Österreich können Sie sich auch an die Datenschutzbehörde wenden.'),
        'CH': dict(loi=' und, für Besucher in der Schweiz, des Bundesgesetzes über den Datenschutz (revDSG)',
                   base=' sowie Art. 31 Abs. 1 revDSG, überwiegendes Interesse',
                   aut=' In der Schweiz können Sie sich auch an den Eidgenössischen Datenschutz- und Öffentlichkeitsbeauftragten (EDÖB) wenden.'),
        '': dict(loi='', base='', aut=''),
    },
    'es': {
        'ES': dict(loi=' y de la Ley Orgánica 3/2018 de Protección de Datos Personales y garantía de los derechos digitales (LOPDGDD)', base='',
                   aut=' En España, también puede reclamar ante la Agencia Española de Protección de Datos (AEPD).'),
        '': dict(loi='', base='', aut=''),
    },
    'nl': {
        'NL': dict(loi=' en de Uitvoeringswet AVG', base='', aut=' In Nederland kunt u ook een klacht indienen bij de Autoriteit Persoonsgegevens.'),
        'BE': dict(loi=' en de Belgische wet van 30 juli 2018 betreffende de bescherming van natuurlijke personen met betrekking tot de verwerking van persoonsgegevens', base='',
                   aut=' In België kunt u ook terecht bij de Gegevensbeschermingsautoriteit (GBA).'),
        '': dict(loi='', base='', aut=''),
    },
}


# --------------------------------------------------------------------------- #
# Textes. «BASE», «LOI», «AUT» : variantes ci-dessus ; «ID» : G-ID sans « G- ».
# Apostrophe typographique partout (’) : les textes passent aussi dans des chaînes JS.
# --------------------------------------------------------------------------- #
T = {}

T['fr'] = dict(
    bc=dict(privacy='Confidentialité', cookies='Cookies', terms='Mentions légales'),
    title=dict(privacy='Politique de confidentialité', cookies='Cookies', terms='Mentions légales'),
    desc=dict(
        privacy_ga='Mesure d’audience Google Analytics avec cookies, sans publicité ; saisies gardées dans votre navigateur ; journaux de l’hébergeur ; vos droits et l’autorité de contrôle.',
        privacy_no='Saisies gardées dans votre navigateur, aucun cookie, journaux de l’hébergeur : les traitements de données du site, vos droits et l’autorité de contrôle.',
        cookies_ga='Des cookies de mesure d’audience Google Analytics, et eux seuls : noms, finalité, durée de 13 mois au plus, fournisseur et moyens de vous y opposer.',
        cookies_no='Le site ne dépose aucun cookie : vos saisies restent dans votre navigateur, rien n’est gardé sur votre appareil.',
        terms='Éditeur, directeur de la publication, hébergeur, absence de conseil, propriété intellectuelle, données personnelles et droit applicable.'),
    base='l’intérêt légitime de l’éditeur (art. 6-1 f du RGPD«BASE»)',
    privacy="""    <h1>Politique de confidentialité</h1>
    <p>Cette page décrit les traitements de données personnelles liés à l’utilisation de {SITE_URL}, conformément aux articles 12 à 14 du règlement (UE) 2016/679 (RGPD)«LOI».</p>
    <h2>1. Responsable du traitement</h2>
    <LegalIdentity lang={lang} />
    <p>Pour toute question relative à vos données : «MAIL». Aucun délégué à la protection des données n’a été désigné, les conditions de l’article 37 du RGPD n’étant pas réunies.</p>
    <h2>2. Vos saisies restent dans votre navigateur</h2>
    <p>Les calculs du site sont exécutés par votre navigateur. Les montants, dates et situations que vous saisissez <strong>ne sont transmis à aucun serveur</strong>, ne sont rattachés à aucun identifiant et restent dans votre navigateur, qui peut les retenir d’une page à l’autre. Le site ne demande ni compte, ni nom, ni adresse électronique. Un lien de partage reprend vos saisies dans l’adresse de la page : ne le transmettez qu’aux personnes de votre choix.</p>
    <h2>3. Traitements réalisés</h2>
    <h3>Journaux de connexion de l’hébergeur</h3>
    <p>L’hébergeur enregistre, à chaque requête, l’adresse IP, la date et l’heure, la page demandée, le navigateur et la page de provenance. Finalité : sécurité du service et diagnostic des pannes. Base juridique : «B». Durée : celle de la politique de l’hébergeur.</p>
    {GA4_ID ? (<>
    <h3>Mesure d’audience avec Google Analytics</h3>
    <p>Le site utilise Google Analytics 4 pour compter ses visites et savoir quelles pages servent : pages vues, page de provenance, durée de la visite, type d’appareil et de navigateur, pays et ville approximatifs. Google Analytics dépose pour cela deux cookies sur votre terminal : <code>_ga</code>, qui distingue les visiteurs par un identifiant aléatoire, et <code>_ga_«ID»</code>, qui garde l’état de la visite. Leur durée de vie est réglée à 13 mois au plus (390 jours) et n’est pas prolongée à chaque visite ; Google prévoit 2 ans par défaut.</p>
    <p>L’adresse IP est anonymisée : Google Analytics 4 ne l’enregistre ni ne la conserve, il s’en sert seulement au moment de la collecte pour déduire un pays et une ville approximatifs. L’adresse de page transmise à Google Analytics est privée de ses paramètres : les saisies d’un lien de partage n’y figurent pas. Le site n’affiche pas de publicité : le stockage publicitaire, les données publicitaires, la personnalisation des annonces et les signaux Google sont désactivés, et les données de mesure ne sont partagées avec aucun annonceur.</p>
    <p>Finalité : mesure d’audience. Base juridique : «B». Fournisseur : «GOOGLE», Irlande. Conservation chez Google : 14 mois pour les données liées aux visites et aux identifiants, puis suppression ; seuls restent des totaux anonymes.</p>
    </>) : (<>
    <h3>Pas de mesure d’audience</h3>
    <p>Le site ne dépose aucun cookie et n’utilise aucun outil d’analyse d’audience ni de publicité.</p>
    </>)}
    {CLARITY_ID && (<>
    <h3>Mesure technique de la stabilité avec Microsoft Clarity, sans cookie</h3>
    <p>Pour repérer les erreurs, les pages lentes et les boutons qui ne réagissent pas, le site utilise Microsoft Clarity en mode sans cookie : Clarity ne dépose aucun cookie, chaque page vue reçoit un identifiant distinct, le texte des pages et vos saisies sont masqués. Clarity reçoit la structure de la page, les clics, le défilement, le type d’appareil, les temps de chargement et les erreurs. Finalité : stabilité du site. Base juridique : «B». Fournisseur : «MS», Irlande. Conservation : 30 jours pour les enregistrements de pages, 13 mois au plus pour les données agrégées.</p>
    </>)}
    <h3>Messages que vous nous envoyez</h3>
    <p>Si vous écrivez à l’adresse de contact, votre adresse électronique et votre message sont gardés le temps de vous répondre et, le cas échéant, de corriger une erreur, puis supprimés au plus tard trois ans après le dernier échange. Base juridique : «B».</p>
    <h2>4. Destinataires</h2>
    <p>Aucune donnée n’est vendue, louée ni cédée. Y accèdent l’hébergeur{GA4_ID && ', Google Ireland Limited pour Google Analytics'}{CLARITY_ID && ', Microsoft Ireland Operations Limited pour Clarity'}, comme sous-traitants au sens de l’article 28 du RGPD. Aucune régie publicitaire n’intervient sur le site.</p>
    <h2>5. Transferts hors de l’Union européenne</h2>
    <p>Les journaux de l’hébergeur peuvent être traités aux États-Unis.{GA4_ID && ' Les données de Google Analytics peuvent être transférées à Google LLC, aux États-Unis.'}{CLARITY_ID && ' Celles de Clarity peuvent l’être à Microsoft Corporation, aux États-Unis.'} Ces transferts sont encadrés par le cadre de protection des données UE–États-Unis (EU–U.S. Data Privacy Framework) et par les clauses contractuelles types de la Commission européenne.</p>
«SITE»    <h2>6. Vos droits</h2>
    <p>Vous disposez des droits d’accès, de rectification, d’effacement, de limitation, d’opposition et de portabilité prévus aux articles 15 à 22 du RGPD. Écrivez à «MAIL» ; nous répondons dans un délai d’un mois. Sans compte utilisateur, nous ne détenons le plus souvent aucune donnée permettant de vous identifier : nous vous le dirons alors.</p>
    {GA4_ID && (<p>Pour vous opposer à la mesure d’audience sans nous écrire : bloquez ou supprimez les cookies dans les réglages de votre navigateur, ou installez le <a href="«OPTOUT»" «EXT»>module de désactivation de Google Analytics</a>. Le site fonctionne alors de la même façon.</p>)}
    {CLARITY_ID && (<p>Pour la mesure de stabilité : bloquez le domaine <code>clarity.ms</code> dans votre navigateur ou avec un bloqueur de contenu.</p>)}
    <p>Vous pouvez introduire une réclamation auprès de l’autorité de contrôle : {LEGAL.supervisoryAuthority} (<a href={LEGAL.supervisoryAuthorityUrl} «EXT»>{LEGAL.supervisoryAuthorityUrl}</a>).«AUT»</p>
    <h2>7. Pas de décision automatisée</h2>
    <p>Le résultat d’un calcul est une estimation faite à votre demande, sur vos saisies, dans votre navigateur. Il ne produit aucun effet juridique et n’est pas une décision automatisée au sens de l’article 22 du RGPD. Aucun profilage n’est pratiqué.</p>
    <p>Voir aussi la page <a href={route('cookies', lang)}>cookies</a>. Dernière mise à jour : {LAST_UPDATED}.</p>""",
    cookies="""    <h1>Cookies</h1>
    {GA4_ID ? (<>
    <p>Le site dépose des cookies de mesure d’audience Google Analytics, et ceux-là seulement : ni cookie publicitaire, ni cookie de réseau social. Le détail des traitements figure dans la <a href={route('privacy', lang)}>politique de confidentialité</a>.</p>
    <h2>Les cookies déposés</h2>
    <table><thead><tr><th>Nom</th><th>Fournisseur</th><th>Finalité</th><th>Durée</th></tr></thead><tbody>
    <tr><td><code>_ga</code></td><td>Google Analytics</td><td>Distinguer les visiteurs par un identifiant aléatoire</td><td>13 mois au plus (390 jours)</td></tr>
    <tr><td><code>_ga_«ID»</code></td><td>Google Analytics</td><td>Garder l’état de la visite en cours</td><td>13 mois au plus (390 jours)</td></tr>
    </tbody></table>
    <p>Ces durées ne sont pas prolongées à chaque visite ; Google prévoit 2 ans par défaut, le site les réduit. Finalité : mesure d’audience (pages vues, provenance, appareil, pays approximatif). L’adresse IP est anonymisée : Google Analytics 4 ne l’enregistre ni ne la conserve. Pas de publicité ni de partage publicitaire : le stockage publicitaire, la personnalisation des annonces et les signaux Google sont désactivés.</p>
    <p>Fournisseur : «GOOGLE», Irlande. Les données peuvent être transférées à Google LLC, aux États-Unis, dans le cadre du EU–U.S. Data Privacy Framework et des clauses contractuelles types de la Commission européenne. Conservation chez Google : 14 mois. Base juridique : «B».</p>
    <h2>Vous opposer à ces cookies</h2>
    <p>Bloquez ou supprimez les cookies dans les réglages de votre navigateur, ou installez le <a href="«OPTOUT»" «EXT»>module de désactivation de Google Analytics</a>. Le site et ses calculs fonctionnent alors de la même façon.</p>
    </>) : (<>
    <p>Le site <strong>ne dépose aucun cookie</strong>. Le détail des traitements figure dans la <a href={route('privacy', lang)}>politique de confidentialité</a>.</p>
    </>)}
    {CLARITY_ID && (<><h2>Microsoft Clarity, sans cookie</h2><p>La stabilité des pages est mesurée avec Microsoft Clarity en mode sans cookie : Clarity ne dépose aucun cookie, chaque page vue reçoit un identifiant à usage unique, le contenu des pages et vos saisies sont masqués. Bloquer <code>clarity.ms</code> l’arrête.</p></>)}
    <h2>Vos saisies</h2>
    <p>Les calculs se font dans votre navigateur : ce que vous saisissez n’est envoyé à aucun serveur ; le navigateur peut le retenir d’une page à l’autre, et l’effacement des données du site le supprime.</p>
    <p>Une question : «MAIL». Mise à jour : {LAST_UPDATED}.</p>""",
    terms_h2='Données personnelles et cookies',
    terms_sec="""    {GA4_ID ? (<p>Les saisies des calculateurs ne quittent pas votre navigateur. Le site dépose des cookies de mesure d’audience Google Analytics (<code>_ga</code>, <code>_ga_«ID»</code>, 13 mois au plus), sans publicité{CLARITY_ID && ' ; la stabilité des pages est mesurée avec Microsoft Clarity, sans cookie'}. Détails, base juridique et moyens de vous y opposer : <a href={route('privacy', lang)}>politique de confidentialité</a> et page <a href={route('cookies', lang)}>cookies</a>.</p>) : (<p>Les saisies des calculateurs ne quittent pas votre navigateur et le site ne dépose aucun cookie{CLARITY_ID && ' ; la stabilité des pages est mesurée de façon anonyme avec Microsoft Clarity, sans cookie'}. Voir la <a href={route('privacy', lang)}>politique de confidentialité</a> et la page <a href={route('cookies', lang)}>cookies</a>.</p>)}""",
    terms="""    <h1>Mentions légales</h1>
    <p>Informations publiées en application de l’article 6 III-1 de la loi n° 2004-575 du 21 juin 2004 pour la confiance dans l’économie numérique.</p>
    <h2>Éditeur du site</h2>
    <LegalIdentity lang={lang} />
    <p>Directeur de la publication : {AUTHOR_NAME}, responsable des contenus publiés sur {SITE_URL}.</p>
    <h2>Hébergeur</h2>
    <LegalIdentity mode="hosting" lang={lang} />
    <h2>Objet du site et absence de conseil</h2>
    <p>Le site met gratuitement à disposition des calculateurs et des guides, à titre informatif. Les résultats sont des estimations calculées à partir des textes et barèmes officiels cités sur chaque page ; ils ne constituent ni un conseil personnalisé, ni une décision, ni un engagement de l’administration. Méthode et limites : <a href={route('method', lang)}>méthode</a>.</p>
    <h2>Limites de responsabilité</h2>
    <p>Les paramètres sont mis à jour et les calculs vérifiés sur des cas de référence, sans garantie d’absence d’erreur. L’éditeur ne peut être tenu responsable d’une décision prise sur la seule base d’une estimation. Une erreur se signale par la page <a href={route('contact', lang)}>contact</a>.</p>
    <h2>Propriété intellectuelle</h2>
    <p>Textes, graphismes et code restent la propriété de l’éditeur ; les courtes citations sont autorisées avec un lien vers la page d’origine.</p>
    <h2>«H2»</h2>
«SEC»
    <h2>Signalement</h2>
    <p>Un contenu illicite se signale à «MAIL», avec l’adresse de la page et le motif.</p>
    <h2>Droit applicable</h2>
    <p>Droit français. À défaut d’accord amiable, les juridictions compétentes de {LEGAL.jurisdiction}. Mise à jour : {LAST_UPDATED}.</p>""",
)

T['en'] = dict(
    bc=dict(privacy='Privacy', cookies='Cookies', terms='Legal notice'),
    title=dict(privacy='Privacy policy', cookies='Cookies', terms='Legal notice'),
    desc=dict(
        privacy_ga='Google Analytics audience measurement with cookies and no advertising; inputs kept in your browser; host logs; your rights and the supervisory authority.',
        privacy_no='Inputs kept in your browser, no cookies, host logs: the data processing behind the site, your rights and the supervisory authority you can contact.',
        cookies_ga='Google Analytics audience measurement cookies and nothing else: names, purpose, a lifetime of 13 months at most, the provider and how to object.',
        cookies_no='The site sets no cookies: what you type stays in your browser and nothing is kept on your device.',
        terms='Publisher, editor in charge, host, no advice, intellectual property, personal data and governing law for this site.'),
    base='the publisher’s legitimate interests (Article 6(1)(f) GDPR«BASE»)',
    privacy="""    <h1>Privacy policy</h1>
    <p>This page describes the processing of personal data linked to the use of {SITE_URL}, under Articles 12 to 14 of Regulation (EU) 2016/679 (GDPR)«LOI».</p>
    <h2>1. Controller</h2>
    <LegalIdentity lang={lang} />
    <p>For any question about your data: «MAIL». No data protection officer has been appointed, as the conditions of Article 37 GDPR are not met.</p>
    <h2>2. What you type stays in your browser</h2>
    <p>The site’s calculations run in your browser. The amounts, dates and circumstances you enter <strong>are sent to no server</strong>, are linked to no identifier and stay in your browser, which may remember them from one page to the next. The site asks for no account, name or email address. A share link carries your inputs in the page address: only send it to people you choose.</p>
    <h2>3. Processing carried out</h2>
    <h3>Host access logs</h3>
    <p>For each request the host records the IP address, date and time, the page requested, the browser and the referring page. Purpose: security of the service and fault diagnosis. Legal basis: «B». Retention: as set by the host’s own policy.</p>
    {GA4_ID ? (<>
    <h3>Audience measurement with Google Analytics</h3>
    <p>The site uses Google Analytics 4 to count visits and see which pages are useful: pages viewed, referring page, visit length, device and browser type, approximate country and city. To do so Google Analytics sets two cookies on your device: <code>_ga</code>, which tells visitors apart with a random identifier, and <code>_ga_«ID»</code>, which keeps the state of the visit. Their lifetime is set to 13 months at most (390 days) and is not extended on each visit; Google’s default is 2 years.</p>
    <p>The IP address is anonymised: Google Analytics 4 neither logs nor stores it, and only uses it at collection time to derive an approximate country and city. The page address sent to Google Analytics is stripped of its parameters, so the inputs carried by a share link are not included. The site shows no advertising: ad storage, ad user data, ad personalisation and Google signals are switched off, and measurement data is shared with no advertiser.</p>
    <p>Purpose: audience measurement. Legal basis: «B». Provider: «GOOGLE», Ireland. Retention at Google: 14 months for visit-level and identifier-level data, then deletion; only anonymous totals remain.</p>
    </>) : (<>
    <h3>No audience measurement</h3>
    <p>The site sets no cookies and uses no analytics or advertising tool.</p>
    </>)}
    {CLARITY_ID && (<>
    <h3>Technical stability monitoring with Microsoft Clarity, cookie-free</h3>
    <p>To spot errors, slow pages and buttons that do not respond, the site uses Microsoft Clarity in cookie-free mode: Clarity sets no cookies, each page view gets its own identifier, and page text and your inputs are masked. Clarity receives the page structure, clicks, scrolling, device type, load times and errors. Purpose: site stability. Legal basis: «B». Provider: «MS», Ireland. Retention: 30 days for page recordings, 13 months at most for aggregated data.</p>
    </>)}
    <h3>Messages you send us</h3>
    <p>If you write to the contact address, your email address and message are kept for as long as needed to reply and, where relevant, fix an error, then deleted no later than three years after the last exchange. Legal basis: «B».</p>
    <h2>4. Recipients</h2>
    <p>No data is sold, rented or passed on. Access is limited to the host{GA4_ID && ', Google Ireland Limited for Google Analytics'}{CLARITY_ID && ', Microsoft Ireland Operations Limited for Clarity'}, acting as processors under Article 28 GDPR. No advertising network operates on the site.</p>
    <h2>5. Transfers outside the European Union</h2>
    <p>Host logs may be processed in the United States.{GA4_ID && ' Google Analytics data may be transferred to Google LLC in the United States.'}{CLARITY_ID && ' Clarity data may be transferred to Microsoft Corporation in the United States.'} These transfers rely on the EU–U.S. Data Privacy Framework and the European Commission’s standard contractual clauses.</p>
«SITE»    <h2>6. Your rights</h2>
    <p>You have the rights of access, rectification, erasure, restriction, objection and portability set out in Articles 15 to 22 GDPR. Write to «MAIL»; we reply within one month. With no user accounts, we usually hold no data that identifies you, and we will tell you so.</p>
    {GA4_ID && (<p>To object to audience measurement without writing to us: block or delete cookies in your browser settings, or install the <a href="«OPTOUT»" «EXT»>Google Analytics opt-out browser add-on</a>. The site works the same way.</p>)}
    {CLARITY_ID && (<p>For stability monitoring: block the <code>clarity.ms</code> domain in your browser or with a content blocker.</p>)}
    <p>You may lodge a complaint with the supervisory authority: {LEGAL.supervisoryAuthority} (<a href={LEGAL.supervisoryAuthorityUrl} «EXT»>{LEGAL.supervisoryAuthorityUrl}</a>).«AUT»</p>
    <h2>7. No automated decision-making</h2>
    <p>A calculation result is an estimate produced at your request, from your inputs, in your browser. It has no legal effect and is not an automated decision under Article 22 GDPR. No profiling takes place.</p>
    <p>See also the <a href={route('cookies', lang)}>cookies</a> page. Last updated: {LAST_UPDATED}.</p>""",
    cookies="""    <h1>Cookies</h1>
    {GA4_ID ? (<>
    <p>The site sets Google Analytics audience measurement cookies and those alone: no advertising cookie, no social media cookie. Details of the processing are in the <a href={route('privacy', lang)}>privacy policy</a>.</p>
    <h2>Cookies set</h2>
    <table><thead><tr><th>Name</th><th>Provider</th><th>Purpose</th><th>Lifetime</th></tr></thead><tbody>
    <tr><td><code>_ga</code></td><td>Google Analytics</td><td>Tell visitors apart with a random identifier</td><td>13 months at most (390 days)</td></tr>
    <tr><td><code>_ga_«ID»</code></td><td>Google Analytics</td><td>Keep the state of the current visit</td><td>13 months at most (390 days)</td></tr>
    </tbody></table>
    <p>These lifetimes are not extended on each visit; Google’s default is 2 years and the site shortens it. Purpose: audience measurement (pages viewed, referrer, device, approximate country). The IP address is anonymised: Google Analytics 4 neither logs nor stores it. No advertising and no ad sharing: ad storage, ad personalisation and Google signals are switched off.</p>
    <p>Provider: «GOOGLE», Ireland. Data may be transferred to Google LLC in the United States under the EU–U.S. Data Privacy Framework and the European Commission’s standard contractual clauses. Retention at Google: 14 months. Legal basis: «B».</p>
    <h2>Objecting to these cookies</h2>
    <p>Block or delete cookies in your browser settings, or install the <a href="«OPTOUT»" «EXT»>Google Analytics opt-out browser add-on</a>. The site and its calculators work the same way.</p>
    </>) : (<>
    <p>The site <strong>sets no cookies</strong>. Details of the processing are in the <a href={route('privacy', lang)}>privacy policy</a>.</p>
    </>)}
    {CLARITY_ID && (<><h2>Microsoft Clarity, cookie-free</h2><p>Page stability is monitored with Microsoft Clarity in cookie-free mode: Clarity sets no cookies, each page view gets a single-use identifier, and page content and your inputs are masked. Blocking <code>clarity.ms</code> stops it.</p></>)}
    <h2>What you type</h2>
    <p>Calculations run in your browser: what you enter is sent to no server; your browser may remember it from one page to the next, and clearing the site’s data removes it.</p>
    <p>Questions: «MAIL». Last updated: {LAST_UPDATED}.</p>""",
    terms_h2='Personal data and cookies',
    terms_sec="""    {GA4_ID ? (<p>What you type in the calculators stays in your browser. The site sets Google Analytics audience measurement cookies (<code>_ga</code>, <code>_ga_«ID»</code>, 13 months at most), with no advertising{CLARITY_ID && '; page stability is monitored with Microsoft Clarity, cookie-free'}. Details, legal basis and how to object: <a href={route('privacy', lang)}>privacy policy</a> and <a href={route('cookies', lang)}>cookies</a> page.</p>) : (<p>What you type in the calculators stays in your browser and the site sets no cookies{CLARITY_ID && '; page stability is monitored anonymously with Microsoft Clarity, cookie-free'}. See the <a href={route('privacy', lang)}>privacy policy</a> and the <a href={route('cookies', lang)}>cookies</a> page.</p>)}""",
    terms="""    <h1>Legal notice</h1>
    <p>Information about the publisher and the conditions of use of {SITE_URL}.</p>
    <h2>Publisher</h2>
    <LegalIdentity lang={lang} />
    <p>Editor in charge: {AUTHOR_NAME}, responsible for the content published on {SITE_URL}.</p>
    <h2>Host</h2>
    <LegalIdentity mode="hosting" lang={lang} />
    <h2>Purpose of the site and no advice</h2>
    <p>The site offers free calculators and guides for information. Results are estimates based on the official rules and rates cited on each page; they are neither personal advice, nor a decision, nor a commitment by any authority. Method and limits: <a href={route('method', lang)}>method</a>.</p>
    <h2>Liability</h2>
    <p>Parameters are updated and calculations checked against reference cases, with no guarantee that errors are absent. The publisher is not liable for a decision made on an estimate alone. Please report errors through the <a href={route('contact', lang)}>contact page</a>.</p>
    <h2>Intellectual property</h2>
    <p>Texts, design and code belong to the publisher; short quotations with a link to the original page are welcome.</p>
    <h2>«H2»</h2>
«SEC»
    <h2>Reporting content</h2>
    <p>Report unlawful content to «MAIL», with the page address and the reason.</p>
    <h2>Governing law</h2>
    <p>French law. Failing an amicable settlement, the competent courts of {LEGAL.jurisdiction}. Last updated: {LAST_UPDATED}.</p>""",
)

T['de'] = dict(
    bc=dict(privacy='Datenschutz', cookies='Cookies', terms='Impressum'),
    title=dict(privacy='Datenschutzerklärung', cookies='Cookies', terms='Impressum'),
    desc=dict(
        privacy_ga='Reichweitenmessung mit Google Analytics und Cookies, ohne Werbung; Eingaben bleiben im Browser; Server-Logs des Hosters; Ihre Rechte und die Aufsichtsbehörde.',
        privacy_no='Eingaben bleiben im Browser, keine Cookies, Server-Logs des Hosters: welche Daten die Seite verarbeitet, Ihre Rechte und die zuständige Aufsichtsbehörde.',
        cookies_ga='Cookies der Reichweitenmessung von Google Analytics und sonst keine: Namen, Zweck, Laufzeit von höchstens 13 Monaten, Anbieter und Widerspruch.',
        cookies_no='Die Seite setzt keine Cookies: Ihre Eingaben bleiben in Ihrem Browser, auf Ihrem Gerät wird nichts gespeichert.',
        terms='Anbieter, inhaltlich Verantwortlicher, Hoster, keine Beratung, Urheberrecht, Datenschutz und anwendbares Recht dieser Seite.'),
    base='das berechtigte Interesse des Anbieters (Art. 6 Abs. 1 lit. f DSGVO«BASE»)',
    privacy="""    <h1>Datenschutzerklärung</h1>
    <p>Diese Seite beschreibt die Verarbeitung personenbezogener Daten bei der Nutzung von {SITE_URL} nach Art. 12 bis 14 der Verordnung (EU) 2016/679 (DSGVO)«LOI».</p>
    <h2>1. Verantwortlicher</h2>
    <LegalIdentity lang={lang} />
    <p>Fragen zu Ihren Daten: «MAIL». Ein Datenschutzbeauftragter ist nicht benannt, da die Voraussetzungen des Art. 37 DSGVO nicht vorliegen.</p>
    <h2>2. Ihre Eingaben bleiben im Browser</h2>
    <p>Die Berechnungen laufen in Ihrem Browser. Beträge, Daten und Angaben zu Ihrer Situation <strong>werden an keinen Server übertragen</strong>, keiner Kennung zugeordnet und bleiben in Ihrem Browser, der sie sich von Seite zu Seite merken kann. Die Seite verlangt weder Konto noch Namen noch E-Mail-Adresse. Ein Teilen-Link enthält Ihre Eingaben in der Adresse der Seite: Geben Sie ihn nur an Personen Ihrer Wahl weiter.</p>
    <h2>3. Verarbeitungen</h2>
    <h3>Server-Logs des Hosters</h3>
    <p>Der Hoster speichert bei jedem Abruf IP-Adresse, Datum und Uhrzeit, die abgerufene Seite, den Browser und die verweisende Seite. Zweck: Sicherheit des Dienstes und Fehlerdiagnose. Rechtsgrundlage: «B». Dauer: nach den Richtlinien des Hosters.</p>
    {GA4_ID ? (<>
    <h3>Reichweitenmessung mit Google Analytics</h3>
    <p>Die Seite nutzt Google Analytics 4, um Besuche zu zählen und zu sehen, welche Seiten weiterhelfen: aufgerufene Seiten, verweisende Seite, Besuchsdauer, Geräte- und Browsertyp, ungefähres Land und ungefähre Stadt. Dazu setzt Google Analytics zwei Cookies auf Ihrem Gerät: <code>_ga</code>, das Besucher über eine zufällige Kennung unterscheidet, und <code>_ga_«ID»</code>, das den Stand des Besuchs speichert. Ihre Laufzeit ist auf höchstens 13 Monate (390 Tage) eingestellt und verlängert sich nicht bei jedem Besuch; Google sieht standardmäßig 2 Jahre vor.</p>
    <p>Die IP-Adresse wird anonymisiert: Google Analytics 4 protokolliert und speichert sie nicht, sondern nutzt sie nur bei der Erfassung, um Land und Stadt ungefähr zu bestimmen. Die an Google Analytics übermittelte Seitenadresse enthält keine Parameter, die Eingaben eines Teilen-Links gehen also nicht mit. Die Seite zeigt keine Werbung: Werbe-Speicherung, Werbedaten, personalisierte Anzeigen und Google-Signale sind abgeschaltet, Messdaten gehen an keinen Werbetreibenden.</p>
    <p>Zweck: Reichweitenmessung. Rechtsgrundlage: «B». Anbieter: «GOOGLE», Irland. Speicherdauer bei Google: 14 Monate für Besuchs- und Kennungsdaten, danach Löschung; es bleiben nur anonyme Summen.</p>
    </>) : (<>
    <h3>Keine Reichweitenmessung</h3>
    <p>Die Seite setzt keine Cookies und nutzt keine Analyse- oder Werbewerkzeuge.</p>
    </>)}
    {CLARITY_ID && (<>
    <h3>Technische Stabilitätsmessung mit Microsoft Clarity, ohne Cookies</h3>
    <p>Um Fehler, langsame Seiten und nicht reagierende Schaltflächen zu finden, nutzt die Seite Microsoft Clarity im cookiefreien Modus: Clarity setzt keine Cookies, jeder Seitenaufruf erhält eine eigene Kennung, Seitentext und Ihre Eingaben sind maskiert. Clarity erhält die Seitenstruktur, Klicks, Scrollen, Gerätetyp, Ladezeiten und Fehler. Zweck: Stabilität der Seite. Rechtsgrundlage: «B». Anbieter: «MS», Irland. Speicherdauer: 30 Tage für Seitenaufzeichnungen, höchstens 13 Monate für zusammengefasste Daten.</p>
    </>)}
    <h3>Nachrichten an uns</h3>
    <p>Schreiben Sie an die Kontaktadresse, werden Ihre E-Mail-Adresse und Ihre Nachricht so lange aufbewahrt, wie es für die Antwort und gegebenenfalls eine Fehlerkorrektur nötig ist, und spätestens drei Jahre nach dem letzten Austausch gelöscht. Rechtsgrundlage: «B».</p>
    <h2>4. Empfänger</h2>
    <p>Daten werden weder verkauft noch vermietet noch weitergegeben. Zugriff haben nur der Hoster{GA4_ID && ', Google Ireland Limited für Google Analytics'}{CLARITY_ID && ', Microsoft Ireland Operations Limited für Clarity'}, jeweils als Auftragsverarbeiter nach Art. 28 DSGVO. Werbenetzwerke sind auf der Seite nicht tätig.</p>
    <h2>5. Übermittlung außerhalb der Europäischen Union</h2>
    <p>Server-Logs des Hosters können in den USA verarbeitet werden.{GA4_ID && ' Daten von Google Analytics können an Google LLC in den USA übermittelt werden.'}{CLARITY_ID && ' Daten von Clarity können an die Microsoft Corporation in den USA übermittelt werden.'} Grundlage sind das EU-U.S. Data Privacy Framework und die Standardvertragsklauseln der Europäischen Kommission.</p>
«SITE»    <h2>6. Ihre Rechte</h2>
    <p>Sie haben die Rechte auf Auskunft, Berichtigung, Löschung, Einschränkung, Widerspruch und Datenübertragbarkeit nach Art. 15 bis 22 DSGVO. Schreiben Sie an «MAIL»; wir antworten innerhalb eines Monats. Ohne Benutzerkonten haben wir meist keine Daten, die Sie identifizieren; das teilen wir Ihnen dann mit.</p>
    {GA4_ID && (<p>Der Reichweitenmessung widersprechen Sie auch ohne Nachricht an uns: Blockieren oder löschen Sie Cookies in den Einstellungen Ihres Browsers, oder installieren Sie das <a href="«OPTOUT»" «EXT»>Browser-Add-on zur Deaktivierung von Google Analytics</a>. Die Seite funktioniert dann genauso.</p>)}
    {CLARITY_ID && (<p>Für die Stabilitätsmessung: Blockieren Sie die Domain <code>clarity.ms</code> im Browser oder mit einem Inhaltsblocker.</p>)}
    <p>Sie können sich bei der Aufsichtsbehörde beschweren: {LEGAL.supervisoryAuthority} (<a href={LEGAL.supervisoryAuthorityUrl} «EXT»>{LEGAL.supervisoryAuthorityUrl}</a>).«AUT»</p>
    <h2>7. Keine automatisierte Entscheidung</h2>
    <p>Ein Rechenergebnis ist eine Schätzung, die auf Ihre Anfrage aus Ihren Eingaben in Ihrem Browser entsteht. Es hat keine Rechtswirkung und ist keine automatisierte Entscheidung nach Art. 22 DSGVO. Ein Profiling findet nicht statt.</p>
    <p>Siehe auch die Seite <a href={route('cookies', lang)}>Cookies</a>. Stand: {LAST_UPDATED}.</p>""",
    cookies="""    <h1>Cookies</h1>
    {GA4_ID ? (<>
    <p>Die Seite setzt Cookies der Reichweitenmessung von Google Analytics und nur diese: keine Werbe-Cookies, keine Cookies sozialer Netzwerke. Einzelheiten stehen in der <a href={route('privacy', lang)}>Datenschutzerklärung</a>.</p>
    <h2>Gesetzte Cookies</h2>
    <table><thead><tr><th>Name</th><th>Anbieter</th><th>Zweck</th><th>Laufzeit</th></tr></thead><tbody>
    <tr><td><code>_ga</code></td><td>Google Analytics</td><td>Besucher über eine zufällige Kennung unterscheiden</td><td>höchstens 13 Monate (390 Tage)</td></tr>
    <tr><td><code>_ga_«ID»</code></td><td>Google Analytics</td><td>Stand des laufenden Besuchs speichern</td><td>höchstens 13 Monate (390 Tage)</td></tr>
    </tbody></table>
    <p>Die Laufzeiten verlängern sich nicht bei jedem Besuch; Google sieht standardmäßig 2 Jahre vor, die Seite verkürzt sie. Zweck: Reichweitenmessung (aufgerufene Seiten, Herkunft, Gerät, ungefähres Land). Die IP-Adresse wird anonymisiert: Google Analytics 4 protokolliert und speichert sie nicht. Werbung und Weitergabe zu Werbezwecken gibt es nicht: Werbe-Speicherung, personalisierte Anzeigen und Google-Signale sind abgeschaltet.</p>
    <p>Anbieter: «GOOGLE», Irland. Daten können an Google LLC in den USA übermittelt werden, auf Grundlage des EU-U.S. Data Privacy Framework und der Standardvertragsklauseln der Europäischen Kommission. Speicherdauer bei Google: 14 Monate. Rechtsgrundlage: «B».</p>
    <h2>Widerspruch</h2>
    <p>Blockieren oder löschen Sie Cookies in den Einstellungen Ihres Browsers, oder installieren Sie das <a href="«OPTOUT»" «EXT»>Browser-Add-on zur Deaktivierung von Google Analytics</a>. Die Seite und ihre Rechner funktionieren dann genauso.</p>
    </>) : (<>
    <p>Die Seite <strong>setzt keine Cookies</strong>. Einzelheiten stehen in der <a href={route('privacy', lang)}>Datenschutzerklärung</a>.</p>
    </>)}
    {CLARITY_ID && (<><h2>Microsoft Clarity, ohne Cookies</h2><p>Die Stabilität der Seiten wird mit Microsoft Clarity im cookiefreien Modus gemessen: Clarity setzt keine Cookies, jeder Seitenaufruf erhält eine Einmal-Kennung, Seiteninhalt und Ihre Eingaben sind maskiert. Wer <code>clarity.ms</code> blockiert, stoppt die Messung.</p></>)}
    <h2>Ihre Eingaben</h2>
    <p>Die Berechnungen laufen in Ihrem Browser: Was Sie eingeben, geht an keinen Server; Ihr Browser kann es sich von Seite zu Seite merken, und beim Löschen der Websitedaten verschwindet es.</p>
    <p>Fragen: «MAIL». Stand: {LAST_UPDATED}.</p>""",
    terms_h2='Datenschutz und Cookies',
    terms_sec="""    {GA4_ID ? (<p>Ihre Eingaben in den Rechnern verlassen Ihren Browser nicht. Die Seite setzt Cookies der Reichweitenmessung von Google Analytics (<code>_ga</code>, <code>_ga_«ID»</code>, höchstens 13 Monate), ohne Werbung{CLARITY_ID && '; die Stabilität der Seiten wird mit Microsoft Clarity ohne Cookies gemessen'}. Einzelheiten, Rechtsgrundlage und Widerspruch: <a href={route('privacy', lang)}>Datenschutzerklärung</a> und Seite <a href={route('cookies', lang)}>Cookies</a>.</p>) : (<p>Ihre Eingaben in den Rechnern verlassen Ihren Browser nicht, und die Seite setzt keine Cookies{CLARITY_ID && '; die Stabilität der Seiten wird anonym mit Microsoft Clarity ohne Cookies gemessen'}. Siehe <a href={route('privacy', lang)}>Datenschutzerklärung</a> und Seite <a href={route('cookies', lang)}>Cookies</a>.</p>)}""",
    terms="""    <h1>Impressum</h1>
    <p>Angaben gemäß § 5 Digitale-Dienste-Gesetz (DDG) und § 18 Abs. 2 Medienstaatsvertrag (MStV) für {SITE_URL}.</p>
    <h2>Anbieter</h2>
    <LegalIdentity lang={lang} />
    <p>Inhaltlich verantwortlich nach § 18 Abs. 2 MStV: {AUTHOR_NAME}, Anschrift wie oben.</p>
    <h2>Hosting</h2>
    <LegalIdentity mode="hosting" lang={lang} />
    <h2>Zweck des Angebots und keine Beratung</h2>
    <p>Die Seite stellt kostenlose Rechner und Ratgeber zur Information bereit. Die Ergebnisse sind unverbindliche Schätzungen auf Grundlage der auf jeder Seite genannten amtlichen Regeln und Werte; sie ersetzen weder eine Beratung noch einen Bescheid. Methode und Grenzen: <a href={route('method', lang)}>Methodik</a>.</p>
    <h2>Haftung</h2>
    <p>Die Parameter werden aktualisiert und die Rechnungen an Referenzfällen geprüft; eine Gewähr für Fehlerfreiheit besteht nicht. Für Entscheidungen, die allein auf einer Schätzung beruhen, haftet der Anbieter nicht. Fehler melden Sie über die <a href={route('contact', lang)}>Kontaktseite</a>.</p>
    <h2>Urheberrecht</h2>
    <p>Texte, Gestaltung und Code gehören dem Anbieter; kurze Zitate mit Link auf die Ursprungsseite sind erlaubt.</p>
    <h2>«H2»</h2>
«SEC»
    <h2>Meldung rechtswidriger Inhalte</h2>
    <p>Rechtswidrige Inhalte melden Sie an «MAIL», mit Adresse der Seite und Grund.</p>
    <h2>Anwendbares Recht</h2>
    <p>Es gilt französisches Recht. Ohne gütliche Einigung sind die Gerichte von {LEGAL.jurisdiction} zuständig. Stand: {LAST_UPDATED}.</p>""",
)

T['es'] = dict(
    bc=dict(privacy='Privacidad', cookies='Cookies', terms='Aviso legal'),
    title=dict(privacy='Política de privacidad', cookies='Cookies', terms='Aviso legal'),
    desc=dict(
        privacy_ga='Medición de audiencia con Google Analytics y cookies, sin publicidad; los datos introducidos quedan en su navegador; registros del alojamiento; sus derechos.',
        privacy_no='Los datos introducidos quedan en su navegador, sin cookies, registros del alojamiento: los tratamientos del sitio, sus derechos y la autoridad de control.',
        cookies_ga='Cookies de medición de audiencia de Google Analytics y ninguna más: nombres, finalidad, duración máxima de 13 meses, proveedor y cómo oponerse.',
        cookies_no='El sitio no instala cookies: lo que introduce se queda en su navegador y no se guarda nada en su dispositivo.',
        terms='Titular, responsable de contenidos, alojamiento, ausencia de asesoramiento, propiedad intelectual, datos personales y ley aplicable.'),
    base='el interés legítimo del titular (art. 6.1.f RGPD«BASE»)',
    privacy="""    <h1>Política de privacidad</h1>
    <p>Esta página describe los tratamientos de datos personales ligados al uso de {SITE_URL}, conforme a los artículos 12 a 14 del Reglamento (UE) 2016/679 (RGPD)«LOI».</p>
    <h2>1. Responsable del tratamiento</h2>
    <LegalIdentity lang={lang} />
    <p>Para cualquier pregunta sobre sus datos: «MAIL». No se ha designado delegado de protección de datos, al no darse las condiciones del artículo 37 del RGPD.</p>
    <h2>2. Lo que introduce se queda en su navegador</h2>
    <p>Los cálculos se ejecutan en su navegador. Los importes, fechas y circunstancias que introduce <strong>no se envían a ningún servidor</strong>, no se asocian a ningún identificador y se quedan en su navegador, que puede recordarlos de una página a otra. El sitio no pide cuenta, nombre ni correo electrónico. Un enlace para compartir incluye sus datos en la dirección de la página: compártalo solo con quien usted elija.</p>
    <h2>3. Tratamientos realizados</h2>
    <h3>Registros del alojamiento</h3>
    <p>El proveedor de alojamiento registra en cada petición la dirección IP, la fecha y la hora, la página solicitada, el navegador y la página de procedencia. Finalidad: seguridad del servicio y diagnóstico de averías. Base jurídica: «B». Plazo: el de la política del proveedor.</p>
    {GA4_ID ? (<>
    <h3>Medición de audiencia con Google Analytics</h3>
    <p>El sitio usa Google Analytics 4 para contar las visitas y saber qué páginas resultan útiles: páginas vistas, página de procedencia, duración de la visita, tipo de dispositivo y de navegador, país y ciudad aproximados. Para ello Google Analytics instala dos cookies en su dispositivo: <code>_ga</code>, que distingue a los visitantes con un identificador aleatorio, y <code>_ga_«ID»</code>, que conserva el estado de la visita. Su duración está fijada en 13 meses como máximo (390 días) y no se prolonga en cada visita; Google prevé 2 años por defecto.</p>
    <p>La dirección IP se anonimiza: Google Analytics 4 no la registra ni la conserva, solo la usa en el momento de la recogida para deducir un país y una ciudad aproximados. La dirección de página enviada a Google Analytics va sin sus parámetros, de modo que los datos de un enlace para compartir no se incluyen. El sitio no muestra publicidad: el almacenamiento publicitario, los datos publicitarios, la personalización de anuncios y las señales de Google están desactivados, y los datos de medición no se comparten con ningún anunciante.</p>
    <p>Finalidad: medición de audiencia. Base jurídica: «B». Proveedor: «GOOGLE», Irlanda. Conservación en Google: 14 meses para los datos de visitas e identificadores, después se suprimen; solo quedan totales anónimos.</p>
    </>) : (<>
    <h3>Sin medición de audiencia</h3>
    <p>El sitio no instala cookies y no usa ninguna herramienta de analítica ni de publicidad.</p>
    </>)}
    {CLARITY_ID && (<>
    <h3>Medición técnica de la estabilidad con Microsoft Clarity, sin cookies</h3>
    <p>Para detectar errores, páginas lentas y botones que no responden, el sitio usa Microsoft Clarity en modo sin cookies: Clarity no instala cookies, cada página vista recibe un identificador propio y el texto de las páginas y sus datos quedan ocultos. Clarity recibe la estructura de la página, los clics, el desplazamiento, el tipo de dispositivo, los tiempos de carga y los errores. Finalidad: estabilidad del sitio. Base jurídica: «B». Proveedor: «MS», Irlanda. Conservación: 30 días para las grabaciones de páginas, 13 meses como máximo para los datos agregados.</p>
    </>)}
    <h3>Mensajes que nos envía</h3>
    <p>Si escribe a la dirección de contacto, su correo y su mensaje se conservan el tiempo necesario para responderle y, en su caso, corregir un error, y se suprimen como tarde tres años después del último intercambio. Base jurídica: «B».</p>
    <h2>4. Destinatarios</h2>
    <p>Ningún dato se vende, alquila ni cede. Solo acceden el proveedor de alojamiento{GA4_ID && ', Google Ireland Limited para Google Analytics'}{CLARITY_ID && ', Microsoft Ireland Operations Limited para Clarity'}, como encargados del tratamiento según el artículo 28 del RGPD. Ninguna red publicitaria interviene en el sitio.</p>
    <h2>5. Transferencias fuera de la Unión Europea</h2>
    <p>Los registros del alojamiento pueden tratarse en Estados Unidos.{GA4_ID && ' Los datos de Google Analytics pueden transferirse a Google LLC, en Estados Unidos.'}{CLARITY_ID && ' Los de Clarity pueden transferirse a Microsoft Corporation, en Estados Unidos.'} Estas transferencias se basan en el Marco de Privacidad de Datos UE-EE. UU. (EU–U.S. Data Privacy Framework) y en las cláusulas contractuales tipo de la Comisión Europea.</p>
«SITE»    <h2>6. Sus derechos</h2>
    <p>Tiene derecho de acceso, rectificación, supresión, limitación, oposición y portabilidad (artículos 15 a 22 del RGPD). Escriba a «MAIL»; respondemos en el plazo de un mes. Sin cuentas de usuario, lo habitual es que no tengamos ningún dato que le identifique, y se lo diremos.</p>
    {GA4_ID && (<p>Para oponerse a la medición de audiencia sin escribirnos: bloquee o elimine las cookies en la configuración de su navegador, o instale el <a href="«OPTOUT»" «EXT»>complemento de inhabilitación de Google Analytics</a>. El sitio funciona igual.</p>)}
    {CLARITY_ID && (<p>Para la medición de estabilidad: bloquee el dominio <code>clarity.ms</code> en su navegador o con un bloqueador de contenidos.</p>)}
    <p>Puede presentar una reclamación ante la autoridad de control: {LEGAL.supervisoryAuthority} (<a href={LEGAL.supervisoryAuthorityUrl} «EXT»>{LEGAL.supervisoryAuthorityUrl}</a>).«AUT»</p>
    <h2>7. Sin decisiones automatizadas</h2>
    <p>El resultado de un cálculo es una estimación hecha a petición suya, con sus datos, en su navegador. No produce efectos jurídicos y no es una decisión automatizada en el sentido del artículo 22 del RGPD. No se elaboran perfiles.</p>
    <p>Véase también la página de <a href={route('cookies', lang)}>cookies</a>. Última actualización: {LAST_UPDATED}.</p>""",
    cookies="""    <h1>Cookies</h1>
    {GA4_ID ? (<>
    <p>El sitio instala cookies de medición de audiencia de Google Analytics y solo esas: ninguna cookie publicitaria ni de redes sociales. El detalle de los tratamientos está en la <a href={route('privacy', lang)}>política de privacidad</a>.</p>
    <h2>Cookies instaladas</h2>
    <table><thead><tr><th>Nombre</th><th>Proveedor</th><th>Finalidad</th><th>Duración</th></tr></thead><tbody>
    <tr><td><code>_ga</code></td><td>Google Analytics</td><td>Distinguir a los visitantes con un identificador aleatorio</td><td>13 meses como máximo (390 días)</td></tr>
    <tr><td><code>_ga_«ID»</code></td><td>Google Analytics</td><td>Conservar el estado de la visita en curso</td><td>13 meses como máximo (390 días)</td></tr>
    </tbody></table>
    <p>Estas duraciones no se prolongan en cada visita; Google prevé 2 años por defecto y el sitio las reduce. Finalidad: medición de audiencia (páginas vistas, procedencia, dispositivo, país aproximado). La dirección IP se anonimiza: Google Analytics 4 no la registra ni la conserva. Sin publicidad ni cesión publicitaria: el almacenamiento publicitario, la personalización de anuncios y las señales de Google están desactivados.</p>
    <p>Proveedor: «GOOGLE», Irlanda. Los datos pueden transferirse a Google LLC, en Estados Unidos, en el marco del EU–U.S. Data Privacy Framework y de las cláusulas contractuales tipo de la Comisión Europea. Conservación en Google: 14 meses. Base jurídica: «B».</p>
    <h2>Cómo oponerse a estas cookies</h2>
    <p>Bloquee o elimine las cookies en la configuración de su navegador, o instale el <a href="«OPTOUT»" «EXT»>complemento de inhabilitación de Google Analytics</a>. El sitio y sus calculadoras funcionan igual.</p>
    </>) : (<>
    <p>El sitio <strong>no instala cookies</strong>. El detalle de los tratamientos está en la <a href={route('privacy', lang)}>política de privacidad</a>.</p>
    </>)}
    {CLARITY_ID && (<><h2>Microsoft Clarity, sin cookies</h2><p>La estabilidad de las páginas se mide con Microsoft Clarity en modo sin cookies: Clarity no instala cookies, cada página vista recibe un identificador de un solo uso y el contenido y sus datos quedan ocultos. Bloquear <code>clarity.ms</code> la detiene.</p></>)}
    <h2>Lo que introduce</h2>
    <p>Los cálculos se hacen en su navegador: lo que introduce no se envía a ningún servidor; el navegador puede recordarlo de una página a otra y se elimina al borrar los datos del sitio.</p>
    <p>Preguntas: «MAIL». Última actualización: {LAST_UPDATED}.</p>""",
    terms_h2='Datos personales y cookies',
    terms_sec="""    {GA4_ID ? (<p>Lo que introduce en las calculadoras no sale de su navegador. El sitio instala cookies de medición de audiencia de Google Analytics (<code>_ga</code>, <code>_ga_«ID»</code>, 13 meses como máximo), sin publicidad{CLARITY_ID && '; la estabilidad de las páginas se mide con Microsoft Clarity, sin cookies'}. Detalles, base jurídica y cómo oponerse: <a href={route('privacy', lang)}>política de privacidad</a> y página de <a href={route('cookies', lang)}>cookies</a>.</p>) : (<p>Lo que introduce en las calculadoras no sale de su navegador y el sitio no instala cookies{CLARITY_ID && '; la estabilidad de las páginas se mide de forma anónima con Microsoft Clarity, sin cookies'}. Véase la <a href={route('privacy', lang)}>política de privacidad</a> y la página de <a href={route('cookies', lang)}>cookies</a>.</p>)}""",
    terms="""    <h1>Aviso legal</h1>
    <p>Información exigida por el artículo 10 de la Ley 34/2002, de servicios de la sociedad de la información y de comercio electrónico (LSSI-CE), para {SITE_URL}.</p>
    <h2>Titular del sitio</h2>
    <LegalIdentity lang={lang} />
    <p>Responsable de los contenidos: {AUTHOR_NAME}.</p>
    <h2>Alojamiento</h2>
    <LegalIdentity mode="hosting" lang={lang} />
    <h2>Objeto del sitio y ausencia de asesoramiento</h2>
    <p>El sitio ofrece gratis calculadoras y guías con fines informativos. Los resultados son estimaciones basadas en las normas y cuantías oficiales citadas en cada página; no son asesoramiento personalizado, ni una resolución, ni un compromiso de la Administración. Método y límites: <a href={route('method', lang)}>metodología</a>.</p>
    <h2>Responsabilidad</h2>
    <p>Los parámetros se actualizan y los cálculos se comprueban con casos de referencia, sin garantía de ausencia de errores. El titular no responde de una decisión tomada solo a partir de una estimación. Los errores se comunican por la página de <a href={route('contact', lang)}>contacto</a>.</p>
    <h2>Propiedad intelectual</h2>
    <p>Textos, diseño y código pertenecen al titular; se permiten citas breves con enlace a la página de origen.</p>
    <h2>«H2»</h2>
«SEC»
    <h2>Comunicación de contenidos ilícitos</h2>
    <p>Comunique cualquier contenido ilícito a «MAIL», con la dirección de la página y el motivo.</p>
    <h2>Ley aplicable</h2>
    <p>Ley francesa. A falta de acuerdo amistoso, son competentes los tribunales de {LEGAL.jurisdiction}. Última actualización: {LAST_UPDATED}.</p>""",
)

T['nl'] = dict(
    bc=dict(privacy='Privacy', cookies='Cookies', terms='Disclaimer'),
    title=dict(privacy='Privacyverklaring', cookies='Cookies', terms='Disclaimer en colofon'),
    desc=dict(
        privacy_ga='Bezoekersmeting met Google Analytics en cookies, zonder advertenties; uw invoer blijft in uw browser; serverlogs van de host; uw rechten en de toezichthouder.',
        privacy_no='Uw invoer blijft in uw browser, geen cookies, serverlogs van de host: welke gegevens de site verwerkt, uw rechten en de bevoegde toezichthouder.',
        cookies_ga='Cookies voor bezoekersmeting van Google Analytics en verder geen: namen, doel, een looptijd van hoogstens 13 maanden, aanbieder en bezwaar.',
        cookies_no='De site plaatst geen cookies: wat u invult blijft in uw browser en er wordt niets op uw apparaat bewaard.',
        terms='Uitgever, verantwoordelijke voor de inhoud, host, geen advies, intellectueel eigendom, persoonsgegevens en toepasselijk recht.'),
    base='het gerechtvaardigd belang van de uitgever (art. 6 lid 1 sub f AVG«BASE»)',
    privacy="""    <h1>Privacyverklaring</h1>
    <p>Deze pagina beschrijft de verwerking van persoonsgegevens bij het gebruik van {SITE_URL}, op grond van de artikelen 12 tot en met 14 van Verordening (EU) 2016/679 (AVG)«LOI».</p>
    <h2>1. Verwerkingsverantwoordelijke</h2>
    <LegalIdentity lang={lang} />
    <p>Vragen over uw gegevens: «MAIL». Er is geen functionaris voor gegevensbescherming aangesteld, omdat niet aan de voorwaarden van artikel 37 AVG is voldaan.</p>
    <h2>2. Uw invoer blijft in uw browser</h2>
    <p>De berekeningen draaien in uw browser. Bedragen, data en omstandigheden die u invult <strong>worden naar geen enkele server gestuurd</strong>, aan geen enkele identificatie gekoppeld en blijven in uw browser, die ze van pagina tot pagina kan onthouden. De site vraagt geen account, naam of e-mailadres. Een deellink bevat uw invoer in het adres van de pagina: stuur hem alleen naar mensen die u kiest.</p>
    <h2>3. Verwerkingen</h2>
    <h3>Serverlogs van de host</h3>
    <p>De host legt bij elk verzoek het IP-adres, de datum en tijd, de opgevraagde pagina, de browser en de verwijzende pagina vast. Doel: beveiliging van de dienst en storingsonderzoek. Grondslag: «B». Bewaartermijn: volgens het beleid van de host.</p>
    {GA4_ID ? (<>
    <h3>Bezoekersmeting met Google Analytics</h3>
    <p>De site gebruikt Google Analytics 4 om bezoeken te tellen en te zien welke pagina’s helpen: bekeken pagina’s, verwijzende pagina, duur van het bezoek, type apparaat en browser, land en stad bij benadering. Daarvoor plaatst Google Analytics twee cookies op uw apparaat: <code>_ga</code>, dat bezoekers onderscheidt met een willekeurige code, en <code>_ga_«ID»</code>, dat de stand van het bezoek bewaart. De looptijd is ingesteld op hoogstens 13 maanden (390 dagen) en wordt niet bij elk bezoek verlengd; Google gaat standaard uit van 2 jaar.</p>
    <p>Het IP-adres wordt geanonimiseerd: Google Analytics 4 legt het niet vast en bewaart het niet, en gebruikt het alleen bij het verzamelen om land en stad bij benadering te bepalen. Het paginaadres dat naar Google Analytics gaat, is ontdaan van parameters, zodat de invoer uit een deellink niet wordt meegestuurd. De site toont geen advertenties: advertentieopslag, advertentiegegevens, gepersonaliseerde advertenties en Google-signalen staan uit, en meetgegevens worden met geen enkele adverteerder gedeeld.</p>
    <p>Doel: bezoekersmeting. Grondslag: «B». Aanbieder: «GOOGLE», Ierland. Bewaartermijn bij Google: 14 maanden voor gegevens op het niveau van bezoeken en codes, daarna verwijdering; alleen anonieme totalen blijven over.</p>
    </>) : (<>
    <h3>Geen bezoekersmeting</h3>
    <p>De site plaatst geen cookies en gebruikt geen analyse- of advertentietools.</p>
    </>)}
    {CLARITY_ID && (<>
    <h3>Technische stabiliteitsmeting met Microsoft Clarity, zonder cookies</h3>
    <p>Om fouten, trage pagina’s en knoppen die niet reageren op te sporen, gebruikt de site Microsoft Clarity in de modus zonder cookies: Clarity plaatst geen cookies, elke paginaweergave krijgt een eigen code en de tekst van de pagina’s en uw invoer worden afgeschermd. Clarity ontvangt de opbouw van de pagina, klikken, scrollen, type apparaat, laadtijden en fouten. Doel: stabiliteit van de site. Grondslag: «B». Aanbieder: «MS», Ierland. Bewaartermijn: 30 dagen voor paginaopnames, hoogstens 13 maanden voor samengevoegde gegevens.</p>
    </>)}
    <h3>Berichten die u ons stuurt</h3>
    <p>Schrijft u naar het contactadres, dan bewaren we uw e-mailadres en bericht zo lang als nodig is om te antwoorden en zo nodig een fout te herstellen, en verwijderen we ze uiterlijk drie jaar na het laatste contact. Grondslag: «B».</p>
    <h2>4. Ontvangers</h2>
    <p>Er worden geen gegevens verkocht, verhuurd of doorgegeven. Toegang hebben alleen de host{GA4_ID && ', Google Ireland Limited voor Google Analytics'}{CLARITY_ID && ', Microsoft Ireland Operations Limited voor Clarity'}, als verwerkers in de zin van artikel 28 AVG. Er is geen advertentienetwerk actief op de site.</p>
    <h2>5. Doorgifte buiten de Europese Unie</h2>
    <p>Serverlogs van de host kunnen in de Verenigde Staten worden verwerkt.{GA4_ID && ' Gegevens van Google Analytics kunnen worden doorgegeven aan Google LLC in de Verenigde Staten.'}{CLARITY_ID && ' Gegevens van Clarity kunnen worden doorgegeven aan Microsoft Corporation in de Verenigde Staten.'} Deze doorgifte steunt op het EU-VS-kader voor gegevensbescherming (EU–U.S. Data Privacy Framework) en de standaardcontractbepalingen van de Europese Commissie.</p>
«SITE»    <h2>6. Uw rechten</h2>
    <p>U hebt recht op inzage, rectificatie, wissing, beperking, bezwaar en overdraagbaarheid (artikelen 15 tot en met 22 AVG). Schrijf naar «MAIL»; we antwoorden binnen een maand. Zonder gebruikersaccounts hebben we meestal geen gegevens die u identificeren; dat laten we u dan weten.</p>
    {GA4_ID && (<p>Bezwaar maken tegen de bezoekersmeting kan ook zonder ons te schrijven: blokkeer of verwijder cookies in de instellingen van uw browser, of installeer de <a href="«OPTOUT»" «EXT»>browser-add-on voor het uitschakelen van Google Analytics</a>. De site werkt dan precies hetzelfde.</p>)}
    {CLARITY_ID && (<p>Voor de stabiliteitsmeting: blokkeer het domein <code>clarity.ms</code> in uw browser of met een contentblocker.</p>)}
    <p>U kunt een klacht indienen bij de toezichthouder: {LEGAL.supervisoryAuthority} (<a href={LEGAL.supervisoryAuthorityUrl} «EXT»>{LEGAL.supervisoryAuthorityUrl}</a>).«AUT»</p>
    <h2>7. Geen geautomatiseerde besluiten</h2>
    <p>Een rekenresultaat is een schatting die op uw verzoek, met uw invoer, in uw browser wordt gemaakt. Het heeft geen rechtsgevolg en is geen geautomatiseerd besluit in de zin van artikel 22 AVG. Er vindt geen profilering plaats.</p>
    <p>Zie ook de pagina <a href={route('cookies', lang)}>cookies</a>. Laatst bijgewerkt: {LAST_UPDATED}.</p>""",
    cookies="""    <h1>Cookies</h1>
    {GA4_ID ? (<>
    <p>De site plaatst cookies voor bezoekersmeting van Google Analytics en alleen die: geen advertentiecookies, geen cookies van sociale netwerken. Alle details staan in de <a href={route('privacy', lang)}>privacyverklaring</a>.</p>
    <h2>Geplaatste cookies</h2>
    <table><thead><tr><th>Naam</th><th>Aanbieder</th><th>Doel</th><th>Looptijd</th></tr></thead><tbody>
    <tr><td><code>_ga</code></td><td>Google Analytics</td><td>Bezoekers onderscheiden met een willekeurige code</td><td>hoogstens 13 maanden (390 dagen)</td></tr>
    <tr><td><code>_ga_«ID»</code></td><td>Google Analytics</td><td>De stand van het lopende bezoek bewaren</td><td>hoogstens 13 maanden (390 dagen)</td></tr>
    </tbody></table>
    <p>Deze looptijden worden niet bij elk bezoek verlengd; Google gaat standaard uit van 2 jaar en de site verkort dat. Doel: bezoekersmeting (bekeken pagina’s, herkomst, apparaat, land bij benadering). Het IP-adres wordt geanonimiseerd: Google Analytics 4 legt het niet vast en bewaart het niet. Geen advertenties en geen delen voor advertenties: advertentieopslag, gepersonaliseerde advertenties en Google-signalen staan uit.</p>
    <p>Aanbieder: «GOOGLE», Ierland. Gegevens kunnen worden doorgegeven aan Google LLC in de Verenigde Staten, op grond van het EU–U.S. Data Privacy Framework en de standaardcontractbepalingen van de Europese Commissie. Bewaartermijn bij Google: 14 maanden. Grondslag: «B».</p>
    <h2>Bezwaar tegen deze cookies</h2>
    <p>Blokkeer of verwijder cookies in de instellingen van uw browser, of installeer de <a href="«OPTOUT»" «EXT»>browser-add-on voor het uitschakelen van Google Analytics</a>. De site en de rekenhulpen werken dan precies hetzelfde.</p>
    </>) : (<>
    <p>De site <strong>plaatst geen cookies</strong>. Alle details staan in de <a href={route('privacy', lang)}>privacyverklaring</a>.</p>
    </>)}
    {CLARITY_ID && (<><h2>Microsoft Clarity, zonder cookies</h2><p>De stabiliteit van de pagina’s wordt gemeten met Microsoft Clarity in de modus zonder cookies: Clarity plaatst geen cookies, elke paginaweergave krijgt een eenmalige code en de inhoud en uw invoer worden afgeschermd. Wie <code>clarity.ms</code> blokkeert, stopt de meting.</p></>)}
    <h2>Wat u invult</h2>
    <p>De berekeningen gebeuren in uw browser: wat u invult gaat naar geen enkele server; uw browser kan het van pagina tot pagina onthouden, en als u de sitegegevens wist, is het weg.</p>
    <p>Vragen: «MAIL». Laatst bijgewerkt: {LAST_UPDATED}.</p>""",
    terms_h2='Persoonsgegevens en cookies',
    terms_sec="""    {GA4_ID ? (<p>Wat u in de rekenhulpen invult, verlaat uw browser niet. De site plaatst cookies voor bezoekersmeting van Google Analytics (<code>_ga</code>, <code>_ga_«ID»</code>, hoogstens 13 maanden), zonder advertenties{CLARITY_ID && '; de stabiliteit van de pagina’s wordt gemeten met Microsoft Clarity, zonder cookies'}. Details, grondslag en bezwaar: <a href={route('privacy', lang)}>privacyverklaring</a> en pagina <a href={route('cookies', lang)}>cookies</a>.</p>) : (<p>Wat u in de rekenhulpen invult, verlaat uw browser niet en de site plaatst geen cookies{CLARITY_ID && '; de stabiliteit van de pagina’s wordt anoniem gemeten met Microsoft Clarity, zonder cookies'}. Zie de <a href={route('privacy', lang)}>privacyverklaring</a> en de pagina <a href={route('cookies', lang)}>cookies</a>.</p>)}""",
    terms="""    <h1>Disclaimer en colofon</h1>
    <p>Gegevens van de aanbieder (artikel 3:15d BW) en gebruiksvoorwaarden van {SITE_URL}.</p>
    <h2>Uitgever</h2>
    <LegalIdentity lang={lang} />
    <p>Verantwoordelijk voor de inhoud: {AUTHOR_NAME}.</p>
    <h2>Hosting</h2>
    <LegalIdentity mode="hosting" lang={lang} />
    <h2>Doel van de site en geen advies</h2>
    <p>De site biedt gratis rekenhulpen en uitleg ter informatie. De uitkomsten zijn schattingen op basis van de officiële regels en bedragen die op elke pagina worden genoemd; ze zijn geen persoonlijk advies, geen besluit en geen toezegging van een instantie. Methode en grenzen: <a href={route('method', lang)}>methode</a>.</p>
    <h2>Aansprakelijkheid</h2>
    <p>De parameters worden bijgewerkt en de berekeningen getoetst aan referentiegevallen, zonder garantie dat ze foutloos zijn. De uitgever is niet aansprakelijk voor een beslissing die alleen op een schatting berust. Fouten meldt u via de <a href={route('contact', lang)}>contactpagina</a>.</p>
    <h2>Intellectueel eigendom</h2>
    <p>Teksten, vormgeving en code zijn eigendom van de uitgever; korte citaten met een link naar de oorspronkelijke pagina zijn toegestaan.</p>
    <h2>«H2»</h2>
«SEC»
    <h2>Melden van onrechtmatige inhoud</h2>
    <p>Meld onrechtmatige inhoud aan «MAIL», met het adres van de pagina en de reden.</p>
    <h2>Toepasselijk recht</h2>
    <p>Frans recht. Bij gebreke van een minnelijke regeling zijn de rechters van {LEGAL.jurisdiction} bevoegd. Laatst bijgewerkt: {LAST_UPDATED}.</p>""",
)


# --------------------------------------------------------------------------- #
# 2026-11-27 (défauts 20 et 22) : sv, nb, da, fi, it, ko. Mêmes faits que fr/en ; textes à relire par un juriste
# natif (voir reports/trame-2026-11-27/ETAT-D2.md).
# --------------------------------------------------------------------------- #
# Pages légales types : suédois (sv), norvégien bokmål (nb), danois (da), finnois (fi).
# Même forme que REG / T / SECTION_DONNEES de _template/scripts/gen-legal-pages.py.
# À relire par un juriste natif avant mise en ligne.

REG_NORD = {
    'sv': {
        'SE': dict(loi=' och lagen (2018:218) med kompletterande bestämmelser till EU:s dataskyddsförordning', base='',
                   aut=' I Sverige kan du också vända dig till Integritetsskyddsmyndigheten (IMY).'),
        'FI': dict(loi=' och dataskyddslagen (1050/2018)', base='',
                   aut=' I Finland kan du också vända dig till dataombudsmannens byrå.'),
        '': dict(loi='', base='', aut=''),
    },
    'nb': {
        'NO': dict(loi=' og personopplysningsloven (lov 15. juni 2018 nr. 38)', base='',
                   aut=' I Norge kan du også klage til Datatilsynet.'),
        '': dict(loi='', base='', aut=''),
    },
    'da': {
        'DK': dict(loi=' og databeskyttelsesloven (lov nr. 502 af 23. maj 2018)', base='',
                   aut=' I Danmark kan du også klage til Datatilsynet.'),
        '': dict(loi='', base='', aut=''),
    },
    'fi': {
        'FI': dict(loi=' ja tietosuojalain (1050/2018)', base='',
                   aut=' Suomessa voit kääntyä myös tietosuojavaltuutetun toimiston puoleen.'),
        '': dict(loi='', base='', aut=''),
    },
}

T_NORD = {}

T_NORD['sv'] = dict(
    bc=dict(privacy='Integritet', cookies='Cookies', terms='Juridisk information'),
    title=dict(privacy='Integritetspolicy', cookies='Cookies', terms='Juridisk information'),
    desc=dict(
        privacy_ga='Besöksmätning med Google Analytics och cookies, utan reklam; uppgifter stannar i webbläsaren; webbhotellets loggar; dina rättigheter och tillsynsmyndigheten.',
        privacy_no='Dina uppgifter stannar i webbläsaren, inga cookies, webbhotellets loggar: hur webbplatsen behandlar personuppgifter, dina rättigheter och tillsynsmyndigheten.',
        cookies_ga='Cookies för besöksmätning med Google Analytics och inga andra: namn, ändamål, en livslängd på högst 13 månader, leverantör och hur du invänder.',
        cookies_no='Webbplatsen använder inga cookies: det du skriver stannar i din webbläsare och ingenting sparas på din enhet efter besöket.',
        terms='Utgivare, ansvarig för innehållet, webbhotell, ingen rådgivning, immateriella rättigheter, personuppgifter och tillämplig lag för webbplatsen.'),
    base='utgivarens berättigade intresse (artikel 6.1 f i dataskyddsförordningen«BASE»)',
    privacy="""    <h1>Integritetspolicy</h1>
    <p>Den här sidan beskriver hur personuppgifter behandlas när du använder {SITE_URL}, i enlighet med artiklarna 12–14 i förordning (EU) 2016/679 (dataskyddsförordningen, GDPR)«LOI».</p>
    <h2>1. Personuppgiftsansvarig</h2>
    <LegalIdentity lang={lang} />
    <p>Frågor om dina uppgifter: «MAIL». Något dataskyddsombud har inte utsetts, eftersom villkoren i artikel 37 i dataskyddsförordningen inte är uppfyllda.</p>
    <h2>2. Det du skriver stannar i din webbläsare</h2>
    <p>Webbplatsens beräkningar körs i din webbläsare. De belopp, datum och förhållanden du anger <strong>skickas inte till någon server</strong>, sparas ingenstans och kopplas inte till någon identifierare. Webbplatsen kräver inget konto, inget namn och ingen e-postadress. En delningslänk innehåller dina uppgifter i sidans adress: skicka den bara till personer du själv väljer.</p>
    <h2>3. Behandlingar</h2>
    <h3>Webbhotellets åtkomstloggar</h3>
    <p>Vid varje förfrågan registrerar webbhotellet IP-adress, datum och tid, den begärda sidan, webbläsaren och den hänvisande sidan. Ändamål: tjänstens säkerhet och felsökning. Rättslig grund: «B». Lagringstid: enligt webbhotellets egen policy.</p>
    {GA4_ID ? (<>
    <h3>Besöksmätning med Google Analytics</h3>
    <p>Webbplatsen använder Google Analytics 4 för att räkna besök och se vilka sidor som är till nytta: visade sidor, hänvisande sida, besökets längd, typ av enhet och webbläsare samt ungefärligt land och ungefärlig ort. För detta placerar Google Analytics två cookies på din enhet: <code>_ga</code>, som skiljer besökare åt med en slumpmässig identifierare, och <code>_ga_«ID»</code>, som håller reda på besökets status. Deras livslängd är inställd på högst 13 månader (390 dagar) och förlängs inte vid varje besök; Googles standard är 2 år.</p>
    <p>IP-adressen anonymiseras: Google Analytics 4 varken loggar eller lagrar den, utan använder den bara vid insamlingen för att härleda ungefärligt land och ungefärlig ort. Sidadressen som skickas till Google Analytics rensas från parametrar, så uppgifterna i en delningslänk följer inte med. Webbplatsen visar ingen reklam: annonslagring, annonsdata om användare, anpassade annonser och Google-signaler är avstängda, och mätdata delas inte med någon annonsör.</p>
    <p>Ändamål: besöksmätning. Rättslig grund: «B». Leverantör: «GOOGLE», Irland. Lagring hos Google: 14 månader för uppgifter på besöks- och identifierarnivå, därefter radering; endast anonyma summor finns kvar.</p>
    </>) : (<>
    <h3>Ingen besöksmätning</h3>
    <p>Webbplatsen använder inga cookies och inga verktyg för analys eller reklam.</p>
    </>)}
    {CLARITY_ID && (<>
    <h3>Teknisk stabilitetsmätning med Microsoft Clarity, utan cookies</h3>
    <p>För att upptäcka fel, långsamma sidor och knappar som inte reagerar använder webbplatsen Microsoft Clarity i cookiefritt läge: Clarity placerar inga cookies, varje sidvisning får en egen identifierare och sidtext och dina uppgifter maskeras. Clarity tar emot sidans struktur, klick, skrollning, enhetstyp, laddningstider och fel. Ändamål: webbplatsens stabilitet. Rättslig grund: «B». Leverantör: «MS», Irland. Lagring: 30 dagar för sidinspelningar, högst 13 månader för sammanställda uppgifter.</p>
    </>)}
    <h3>Meddelanden du skickar oss</h3>
    <p>Om du skriver till kontaktadressen sparas din e-postadress och ditt meddelande så länge som behövs för att svara och, i förekommande fall, rätta ett fel, och raderas senast tre år efter den senaste kontakten. Rättslig grund: «B».</p>
    <h2>4. Mottagare</h2>
    <p>Inga uppgifter säljs, hyrs ut eller lämnas vidare. Tillgång har endast webbhotellet{GA4_ID && ', Google Ireland Limited för Google Analytics'}{CLARITY_ID && ', Microsoft Ireland Operations Limited för Clarity'}, i egenskap av personuppgiftsbiträden enligt artikel 28 i dataskyddsförordningen. Inga annonsnätverk är verksamma på webbplatsen.</p>
    <h2>5. Överföringar utanför EU/EES</h2>
    <p>Webbhotellets loggar kan behandlas i USA.{GA4_ID && ' Uppgifter från Google Analytics kan överföras till Google LLC i USA.'}{CLARITY_ID && ' Uppgifter från Clarity kan överföras till Microsoft Corporation i USA.'} Överföringarna grundas på EU–U.S. Data Privacy Framework och Europeiska kommissionens standardavtalsklausuler.</p>
«SITE»    <h2>6. Dina rättigheter</h2>
    <p>Du har rätt till tillgång, rättelse, radering, begränsning, invändning och dataportabilitet enligt artiklarna 15–22 i dataskyddsförordningen. Skriv till «MAIL»; vi svarar inom en månad. Eftersom det inte finns några användarkonton har vi oftast inga uppgifter som identifierar dig, och då meddelar vi dig det.</p>
    {GA4_ID && (<p>För att invända mot besöksmätningen utan att skriva till oss: blockera eller radera cookies i webbläsarens inställningar, eller installera <a href="«OPTOUT»" «EXT»>webbläsartillägget för att välja bort Google Analytics</a>. Webbplatsen fungerar på samma sätt.</p>)}
    {CLARITY_ID && (<p>För stabilitetsmätningen: blockera domänen <code>clarity.ms</code> i webbläsaren eller med en innehållsblockerare.</p>)}
    <p>Du kan lämna in ett klagomål till tillsynsmyndigheten: {LEGAL.supervisoryAuthority} (<a href={LEGAL.supervisoryAuthorityUrl} «EXT»>{LEGAL.supervisoryAuthorityUrl}</a>).«AUT»</p>
    <h2>7. Inget automatiserat beslutsfattande</h2>
    <p>Ett beräkningsresultat är en uppskattning som tas fram på din begäran, utifrån dina uppgifter, i din webbläsare. Det har ingen rättslig verkan och är inte ett automatiserat beslut enligt artikel 22 i dataskyddsförordningen. Ingen profilering förekommer.</p>
    <p>Se även sidan om <a href={route('cookies', lang)}>cookies</a>. Senast uppdaterad: {LAST_UPDATED}.</p>""",
    cookies="""    <h1>Cookies</h1>
    {GA4_ID ? (<>
    <p>Webbplatsen använder cookies för besöksmätning med Google Analytics och endast dessa: inga reklamcookies, inga cookies från sociala medier. Behandlingen beskrivs i detalj i <a href={route('privacy', lang)}>integritetspolicyn</a>.</p>
    <h2>Cookies som används</h2>
    <table><thead><tr><th>Namn</th><th>Leverantör</th><th>Ändamål</th><th>Livslängd</th></tr></thead><tbody>
    <tr><td><code>_ga</code></td><td>Google Analytics</td><td>Skilja besökare åt med en slumpmässig identifierare</td><td>högst 13 månader (390 dagar)</td></tr>
    <tr><td><code>_ga_«ID»</code></td><td>Google Analytics</td><td>Hålla reda på det pågående besökets status</td><td>högst 13 månader (390 dagar)</td></tr>
    </tbody></table>
    <p>Livslängderna förlängs inte vid varje besök; Googles standard är 2 år och webbplatsen förkortar den. Ändamål: besöksmätning (visade sidor, hänvisning, enhet, ungefärligt land). IP-adressen anonymiseras: Google Analytics 4 varken loggar eller lagrar den. Ingen reklam och ingen delning för reklamändamål: annonslagring, anpassade annonser och Google-signaler är avstängda.</p>
    <p>Leverantör: «GOOGLE», Irland. Uppgifter kan överföras till Google LLC i USA med stöd av EU–U.S. Data Privacy Framework och Europeiska kommissionens standardavtalsklausuler. Lagring hos Google: 14 månader. Rättslig grund: «B».</p>
    <h2>Invända mot dessa cookies</h2>
    <p>Blockera eller radera cookies i webbläsarens inställningar, eller installera <a href="«OPTOUT»" «EXT»>webbläsartillägget för att välja bort Google Analytics</a>. Webbplatsen och dess räknare fungerar på samma sätt.</p>
    </>) : (<>
    <p>Webbplatsen <strong>använder inga cookies</strong>. Behandlingen beskrivs i detalj i <a href={route('privacy', lang)}>integritetspolicyn</a>.</p>
    </>)}
    {CLARITY_ID && (<><h2>Microsoft Clarity, utan cookies</h2><p>Sidornas stabilitet mäts med Microsoft Clarity i cookiefritt läge: Clarity placerar inga cookies, varje sidvisning får en engångsidentifierare och sidinnehåll och dina uppgifter maskeras. Att blockera <code>clarity.ms</code> stoppar mätningen.</p></>)}
    <h2>Det du skriver</h2>
    <p>Beräkningarna görs i din webbläsare: det du anger skickas inte till någon server och försvinner när du stänger sidan.</p>
    <p>Frågor: «MAIL». Senast uppdaterad: {LAST_UPDATED}.</p>""",
    terms_h2='Personuppgifter och cookies',
    terms_sec="""    {GA4_ID ? (<p>Det du skriver i räknarna stannar i din webbläsare. Webbplatsen använder cookies för besöksmätning med Google Analytics (<code>_ga</code>, <code>_ga_«ID»</code>, högst 13 månader), utan reklam{CLARITY_ID && '; sidornas stabilitet mäts med Microsoft Clarity, utan cookies'}. Detaljer, rättslig grund och hur du invänder: <a href={route('privacy', lang)}>integritetspolicy</a> och sidan om <a href={route('cookies', lang)}>cookies</a>.</p>) : (<p>Det du skriver i räknarna stannar i din webbläsare och webbplatsen använder inga cookies{CLARITY_ID && '; sidornas stabilitet mäts anonymt med Microsoft Clarity, utan cookies'}. Se <a href={route('privacy', lang)}>integritetspolicyn</a> och sidan om <a href={route('cookies', lang)}>cookies</a>.</p>)}""",
    terms="""    <h1>Juridisk information</h1>
    <p>Uppgifter om utgivaren av {SITE_URL} och villkoren för användningen av webbplatsen.</p>
    <h2>Utgivare</h2>
    <LegalIdentity lang={lang} />
    <p>Ansvarig för innehållet: {AUTHOR_NAME}, som ansvarar för det innehåll som publiceras på {SITE_URL}.</p>
    <h2>Webbhotell</h2>
    <LegalIdentity mode="hosting" lang={lang} />
    <h2>Webbplatsens syfte och ingen rådgivning</h2>
    <p>Webbplatsen erbjuder kostnadsfria räknare och guider i informationssyfte. Resultaten är uppskattningar som bygger på de officiella regler och belopp som anges på varje sida; de utgör varken personlig rådgivning, ett beslut eller ett åtagande från någon myndighet. Metod och begränsningar: <a href={route('method', lang)}>metod</a>.</p>
    <h2>Ansvarsbegränsning</h2>
    <p>Parametrarna uppdateras och beräkningarna kontrolleras mot referensfall, utan garanti för att fel inte förekommer. Utgivaren ansvarar inte för ett beslut som fattas enbart på grundval av en uppskattning. Rapportera fel via <a href={route('contact', lang)}>kontaktsidan</a>.</p>
    <h2>Immateriella rättigheter</h2>
    <p>Texter, formgivning och kod tillhör utgivaren; korta citat med en länk till originalsidan är tillåtna.</p>
    <h2>«H2»</h2>
«SEC»
    <h2>Anmälan av olagligt innehåll</h2>
    <p>Anmäl olagligt innehåll till «MAIL» och ange sidans adress och skälet.</p>
    <h2>Tillämplig lag</h2>
    <p>Fransk lag tillämpas. Om en tvist inte kan lösas i godo är domstolarna i {LEGAL.jurisdiction} behöriga. Senast uppdaterad: {LAST_UPDATED}.</p>""",
)

T_NORD['nb'] = dict(
    bc=dict(privacy='Personvern', cookies='Informasjonskapsler', terms='Juridisk informasjon'),
    title=dict(privacy='Personvernerklæring', cookies='Informasjonskapsler', terms='Juridisk informasjon'),
    desc=dict(
        privacy_ga='Besøksmåling med Google Analytics og informasjonskapsler, uten reklame; data blir i nettleseren; serverlogger; dine rettigheter og tilsynsmyndigheten.',
        privacy_no='Det du skriver blir i nettleseren, ingen informasjonskapsler, serverlogger: hvordan nettstedet behandler data, dine rettigheter og tilsynsmyndigheten.',
        cookies_ga='Informasjonskapsler for besøksmåling med Google Analytics og ingen andre: navn, formål, levetid på høyst 13 måneder, leverandør og hvordan du protesterer.',
        cookies_no='Nettstedet bruker ingen informasjonskapsler: det du skriver, blir i nettleseren din, og ingenting lagres på enheten din.',
        terms='Utgiver, ansvarlig for innholdet, driftsleverandør, ingen rådgivning, opphavsrett, personopplysninger og lovvalg for dette nettstedet.'),
    base='utgiverens berettigede interesse (personvernforordningen artikkel 6 nr. 1 bokstav f«BASE»)',
    privacy="""    <h1>Personvernerklæring</h1>
    <p>Denne siden beskriver behandlingen av personopplysninger knyttet til bruken av {SITE_URL}, i samsvar med artikkel 12 til 14 i forordning (EU) 2016/679 (personvernforordningen, GDPR)«LOI».</p>
    <h2>1. Behandlingsansvarlig</h2>
    <LegalIdentity lang={lang} />
    <p>Spørsmål om dine opplysninger: «MAIL». Det er ikke utnevnt noe personvernombud, ettersom vilkårene i personvernforordningen artikkel 37 ikke er oppfylt.</p>
    <h2>2. Det du skriver, blir i nettleseren din</h2>
    <p>Nettstedets beregninger utføres i nettleseren din. Beløpene, datoene og forholdene du oppgir, <strong>sendes ikke til noen server</strong>, lagres ingen steder og knyttes ikke til noen identifikator. Nettstedet ber ikke om konto, navn eller e-postadresse. En delingslenke inneholder det du har skrevet, i sidens adresse: send den bare til personer du selv velger.</p>
    <h2>3. Behandlinger</h2>
    <h3>Driftsleverandørens tilgangslogger</h3>
    <p>For hver forespørsel registrerer driftsleverandøren IP-adresse, dato og klokkeslett, siden som ble forespurt, nettleseren og den henvisende siden. Formål: tjenestens sikkerhet og feilsøking. Behandlingsgrunnlag: «B». Lagringstid: etter driftsleverandørens egne retningslinjer.</p>
    {GA4_ID ? (<>
    <h3>Besøksmåling med Google Analytics</h3>
    <p>Nettstedet bruker Google Analytics 4 til å telle besøk og se hvilke sider som er nyttige: viste sider, henvisende side, besøkets varighet, type enhet og nettleser samt omtrentlig land og by. For å gjøre dette lagrer Google Analytics to informasjonskapsler på enheten din: <code>_ga</code>, som skiller besøkende fra hverandre med en tilfeldig identifikator, og <code>_ga_«ID»</code>, som holder rede på besøkets status. Levetiden deres er satt til høyst 13 måneder (390 dager) og forlenges ikke ved hvert besøk; Googles standard er 2 år.</p>
    <p>IP-adressen anonymiseres: Google Analytics 4 verken logger eller lagrer den, men bruker den bare ved innsamlingen til å utlede omtrentlig land og by. Sideadressen som sendes til Google Analytics, fjernes for parametere, slik at det som ligger i en delingslenke, ikke følger med. Nettstedet viser ingen reklame: annonselagring, annonsedata om brukere, tilpassede annonser og Google-signaler er slått av, og måledata deles ikke med noen annonsør.</p>
    <p>Formål: besøksmåling. Behandlingsgrunnlag: «B». Leverandør: «GOOGLE», Irland. Lagring hos Google: 14 måneder for data på besøks- og identifikatornivå, deretter sletting; bare anonyme totaler blir igjen.</p>
    </>) : (<>
    <h3>Ingen besøksmåling</h3>
    <p>Nettstedet bruker ingen informasjonskapsler og ingen verktøy for analyse eller reklame.</p>
    </>)}
    {CLARITY_ID && (<>
    <h3>Teknisk stabilitetsmåling med Microsoft Clarity, uten informasjonskapsler</h3>
    <p>For å oppdage feil, trege sider og knapper som ikke reagerer, bruker nettstedet Microsoft Clarity i modus uten informasjonskapsler: Clarity lagrer ingen informasjonskapsler, hver sidevisning får sin egen identifikator, og sidetekst og det du skriver, maskeres. Clarity mottar sidens struktur, klikk, rulling, enhetstype, lastetider og feil. Formål: nettstedets stabilitet. Behandlingsgrunnlag: «B». Leverandør: «MS», Irland. Lagring: 30 dager for sideopptak, høyst 13 måneder for sammenstilte data.</p>
    </>)}
    <h3>Meldinger du sender oss</h3>
    <p>Hvis du skriver til kontaktadressen, lagres e-postadressen din og meldingen så lenge det er nødvendig for å svare og eventuelt rette en feil, og slettes senest tre år etter siste kontakt. Behandlingsgrunnlag: «B».</p>
    <h2>4. Mottakere</h2>
    <p>Ingen opplysninger selges, leies ut eller gis videre. Tilgang har bare driftsleverandøren{GA4_ID && ', Google Ireland Limited for Google Analytics'}{CLARITY_ID && ', Microsoft Ireland Operations Limited for Clarity'}, som databehandlere etter personvernforordningen artikkel 28. Ingen annonsenettverk er aktive på nettstedet.</p>
    <h2>5. Overføring utenfor EØS</h2>
    <p>Driftsleverandørens logger kan behandles i USA.{GA4_ID && ' Data fra Google Analytics kan overføres til Google LLC i USA.'}{CLARITY_ID && ' Data fra Clarity kan overføres til Microsoft Corporation i USA.'} Overføringene bygger på EU–U.S. Data Privacy Framework og EU-kommisjonens standard personvernbestemmelser (standardavtaler).</p>
«SITE»    <h2>6. Dine rettigheter</h2>
    <p>Du har rett til innsyn, retting, sletting, begrensning, protest og dataportabilitet etter personvernforordningen artikkel 15 til 22. Skriv til «MAIL»; vi svarer innen én måned. Siden det ikke finnes brukerkontoer, har vi som regel ingen opplysninger som identifiserer deg, og det vil vi i så fall si fra om.</p>
    {GA4_ID && (<p>Slik protesterer du mot besøksmålingen uten å skrive til oss: blokker eller slett informasjonskapsler i nettleserinnstillingene, eller installer <a href="«OPTOUT»" «EXT»>nettlesertillegget for å reservere deg mot Google Analytics</a>. Nettstedet fungerer på samme måte.</p>)}
    {CLARITY_ID && (<p>For stabilitetsmålingen: blokker domenet <code>clarity.ms</code> i nettleseren eller med en innholdsblokkerer.</p>)}
    <p>Du kan klage til tilsynsmyndigheten: {LEGAL.supervisoryAuthority} (<a href={LEGAL.supervisoryAuthorityUrl} «EXT»>{LEGAL.supervisoryAuthorityUrl}</a>).«AUT»</p>
    <h2>7. Ingen automatiserte avgjørelser</h2>
    <p>Et beregningsresultat er et anslag som lages på din forespørsel, ut fra det du har skrevet, i nettleseren din. Det har ingen rettsvirkning og er ikke en automatisert avgjørelse etter personvernforordningen artikkel 22. Det foretas ingen profilering.</p>
    <p>Se også siden om <a href={route('cookies', lang)}>informasjonskapsler</a>. Sist oppdatert: {LAST_UPDATED}.</p>""",
    cookies="""    <h1>Informasjonskapsler</h1>
    {GA4_ID ? (<>
    <p>Nettstedet bruker informasjonskapsler for besøksmåling med Google Analytics og bare disse: ingen reklamekapsler, ingen kapsler fra sosiale medier. Behandlingen er beskrevet i detalj i <a href={route('privacy', lang)}>personvernerklæringen</a>.</p>
    <h2>Informasjonskapsler som brukes</h2>
    <table><thead><tr><th>Navn</th><th>Leverandør</th><th>Formål</th><th>Levetid</th></tr></thead><tbody>
    <tr><td><code>_ga</code></td><td>Google Analytics</td><td>Skille besøkende fra hverandre med en tilfeldig identifikator</td><td>høyst 13 måneder (390 dager)</td></tr>
    <tr><td><code>_ga_«ID»</code></td><td>Google Analytics</td><td>Holde rede på statusen til det pågående besøket</td><td>høyst 13 måneder (390 dager)</td></tr>
    </tbody></table>
    <p>Levetidene forlenges ikke ved hvert besøk; Googles standard er 2 år, og nettstedet forkorter den. Formål: besøksmåling (viste sider, henvisning, enhet, omtrentlig land). IP-adressen anonymiseres: Google Analytics 4 verken logger eller lagrer den. Ingen reklame og ingen deling til reklameformål: annonselagring, tilpassede annonser og Google-signaler er slått av.</p>
    <p>Leverandør: «GOOGLE», Irland. Data kan overføres til Google LLC i USA på grunnlag av EU–U.S. Data Privacy Framework og EU-kommisjonens standard personvernbestemmelser (standardavtaler). Lagring hos Google: 14 måneder. Behandlingsgrunnlag: «B».</p>
    <h2>Protestere mot disse informasjonskapslene</h2>
    <p>Blokker eller slett informasjonskapsler i nettleserinnstillingene, eller installer <a href="«OPTOUT»" «EXT»>nettlesertillegget for å reservere deg mot Google Analytics</a>. Nettstedet og kalkulatorene fungerer på samme måte.</p>
    </>) : (<>
    <p>Nettstedet <strong>bruker ingen informasjonskapsler</strong>. Behandlingen er beskrevet i detalj i <a href={route('privacy', lang)}>personvernerklæringen</a>.</p>
    </>)}
    {CLARITY_ID && (<><h2>Microsoft Clarity, uten informasjonskapsler</h2><p>Sidenes stabilitet måles med Microsoft Clarity i modus uten informasjonskapsler: Clarity lagrer ingen informasjonskapsler, hver sidevisning får en engangsidentifikator, og sideinnhold og det du skriver, maskeres. Blokkerer du <code>clarity.ms</code>, stanses målingen.</p></>)}
    <h2>Det du skriver</h2>
    <p>Beregningene skjer i nettleseren din: det du oppgir, sendes ikke til noen server og forsvinner når du lukker siden.</p>
    <p>Spørsmål: «MAIL». Sist oppdatert: {LAST_UPDATED}.</p>""",
    terms_h2='Personopplysninger og informasjonskapsler',
    terms_sec="""    {GA4_ID ? (<p>Det du skriver i kalkulatorene, blir i nettleseren din. Nettstedet bruker informasjonskapsler for besøksmåling med Google Analytics (<code>_ga</code>, <code>_ga_«ID»</code>, høyst 13 måneder), uten reklame{CLARITY_ID && '; sidenes stabilitet måles med Microsoft Clarity, uten informasjonskapsler'}. Detaljer, behandlingsgrunnlag og hvordan du protesterer: <a href={route('privacy', lang)}>personvernerklæring</a> og siden om <a href={route('cookies', lang)}>informasjonskapsler</a>.</p>) : (<p>Det du skriver i kalkulatorene, blir i nettleseren din, og nettstedet bruker ingen informasjonskapsler{CLARITY_ID && '; sidenes stabilitet måles anonymt med Microsoft Clarity, uten informasjonskapsler'}. Se <a href={route('privacy', lang)}>personvernerklæringen</a> og siden om <a href={route('cookies', lang)}>informasjonskapsler</a>.</p>)}""",
    terms="""    <h1>Juridisk informasjon</h1>
    <p>Opplysninger om utgiveren av {SITE_URL} og vilkårene for bruk av nettstedet.</p>
    <h2>Utgiver</h2>
    <LegalIdentity lang={lang} />
    <p>Ansvarlig for innholdet: {AUTHOR_NAME}, som har ansvaret for innholdet som publiseres på {SITE_URL}.</p>
    <h2>Driftsleverandør</h2>
    <LegalIdentity mode="hosting" lang={lang} />
    <h2>Nettstedets formål og ingen rådgivning</h2>
    <p>Nettstedet tilbyr gratis kalkulatorer og veiledninger til informasjon. Resultatene er anslag basert på de offisielle reglene og satsene som er oppgitt på hver side; de er verken personlig rådgivning, et vedtak eller en forpliktelse fra noen myndighet. Metode og begrensninger: <a href={route('method', lang)}>metode</a>.</p>
    <h2>Ansvarsbegrensning</h2>
    <p>Parameterne oppdateres og beregningene kontrolleres mot referansetilfeller, uten garanti for at feil ikke forekommer. Utgiveren er ikke ansvarlig for en beslutning som tas bare på grunnlag av et anslag. Meld fra om feil via <a href={route('contact', lang)}>kontaktsiden</a>.</p>
    <h2>Opphavsrett</h2>
    <p>Tekster, design og kode tilhører utgiveren; korte sitater med lenke til originalsiden er tillatt.</p>
    <h2>«H2»</h2>
«SEC»
    <h2>Melding om ulovlig innhold</h2>
    <p>Meld fra om ulovlig innhold til «MAIL», med sidens adresse og begrunnelse.</p>
    <h2>Lovvalg</h2>
    <p>Fransk rett gjelder. Dersom det ikke oppnås en minnelig løsning, er domstolene i {LEGAL.jurisdiction} kompetente. Sist oppdatert: {LAST_UPDATED}.</p>""",
)

T_NORD['da'] = dict(
    bc=dict(privacy='Privatliv', cookies='Cookies', terms='Juridisk information'),
    title=dict(privacy='Privatlivspolitik', cookies='Cookies', terms='Juridisk information'),
    desc=dict(
        privacy_ga='Besøgsmåling med Google Analytics og cookies, uden reklame; dine indtastninger bliver i browseren; serverlogfiler; dine rettigheder og tilsynsmyndigheden.',
        privacy_no='Dine indtastninger bliver i browseren, ingen cookies, serverlogfiler: hvordan sitet behandler personoplysninger, dine rettigheder og tilsynsmyndigheden.',
        cookies_ga='Cookies til besøgsmåling med Google Analytics og ingen andre: navne, formål, en levetid på højst 13 måneder, udbyder og hvordan du gør indsigelse.',
        cookies_no='Sitet sætter ingen cookies overhovedet: det, du indtaster, bliver i din browser, og intet gemmes på din enhed efter besøget.',
        terms='Udgiver, ansvarlig for indholdet, hostingudbyder, ingen rådgivning, ophavsret, personoplysninger og lovvalg for dette website.'),
    base='udgiverens legitime interesse (databeskyttelsesforordningens artikel 6, stk. 1, litra f«BASE»)',
    privacy="""    <h1>Privatlivspolitik</h1>
    <p>Denne side beskriver behandlingen af personoplysninger i forbindelse med brugen af {SITE_URL}, jf. artikel 12-14 i forordning (EU) 2016/679 (databeskyttelsesforordningen, GDPR)«LOI».</p>
    <h2>1. Dataansvarlig</h2>
    <LegalIdentity lang={lang} />
    <p>Spørgsmål om dine oplysninger: «MAIL». Der er ikke udpeget en databeskyttelsesrådgiver, da betingelserne i databeskyttelsesforordningens artikel 37 ikke er opfyldt.</p>
    <h2>2. Det, du indtaster, bliver i din browser</h2>
    <p>Sitets beregninger udføres i din browser. De beløb, datoer og forhold, du indtaster, <strong>sendes ikke til nogen server</strong>, gemmes ingen steder og knyttes ikke til nogen identifikator. Sitet beder hverken om en konto, et navn eller en e-mailadresse. Et delingslink indeholder dine indtastninger i sidens adresse: send det kun til personer, du selv vælger.</p>
    <h2>3. Behandlinger</h2>
    <h3>Hostingudbyderens adgangslogfiler</h3>
    <p>Ved hver forespørgsel registrerer hostingudbyderen IP-adresse, dato og klokkeslæt, den ønskede side, browseren og den henvisende side. Formål: tjenestens sikkerhed og fejlfinding. Retsgrundlag: «B». Opbevaringsperiode: efter hostingudbyderens egen politik.</p>
    {GA4_ID ? (<>
    <h3>Besøgsmåling med Google Analytics</h3>
    <p>Sitet bruger Google Analytics 4 til at tælle besøg og se, hvilke sider der er nyttige: viste sider, henvisende side, besøgets varighed, type af enhed og browser samt omtrentligt land og by. Til det formål sætter Google Analytics to cookies på din enhed: <code>_ga</code>, der adskiller besøgende ved hjælp af en tilfældig identifikator, og <code>_ga_«ID»</code>, der holder styr på besøgets status. Deres levetid er sat til højst 13 måneder (390 dage) og forlænges ikke ved hvert besøg; Googles standard er 2 år.</p>
    <p>IP-adressen anonymiseres: Google Analytics 4 hverken logger eller gemmer den, men bruger den kun ved indsamlingen til at udlede et omtrentligt land og en omtrentlig by. Sideadressen, der sendes til Google Analytics, renses for parametre, så indtastningerne i et delingslink ikke kommer med. Sitet viser ingen reklamer: annoncelagring, annoncedata om brugere, personaliserede annoncer og Google-signaler er slået fra, og måledata deles ikke med nogen annoncør.</p>
    <p>Formål: besøgsmåling. Retsgrundlag: «B». Udbyder: «GOOGLE», Irland. Opbevaring hos Google: 14 måneder for data på besøgs- og identifikatorniveau, derefter sletning; kun anonyme totaler bevares.</p>
    </>) : (<>
    <h3>Ingen besøgsmåling</h3>
    <p>Sitet sætter ingen cookies og bruger ingen værktøjer til analyse eller reklame.</p>
    </>)}
    {CLARITY_ID && (<>
    <h3>Teknisk stabilitetsmåling med Microsoft Clarity, uden cookies</h3>
    <p>For at finde fejl, langsomme sider og knapper, der ikke reagerer, bruger sitet Microsoft Clarity i cookiefri tilstand: Clarity sætter ingen cookies, hver sidevisning får sin egen identifikator, og sidetekst og dine indtastninger maskeres. Clarity modtager sidens struktur, klik, scroll, enhedstype, indlæsningstider og fejl. Formål: sitets stabilitet. Retsgrundlag: «B». Udbyder: «MS», Irland. Opbevaring: 30 dage for sideoptagelser, højst 13 måneder for sammenfattede data.</p>
    </>)}
    <h3>Beskeder, du sender os</h3>
    <p>Hvis du skriver til kontaktadressen, opbevares din e-mailadresse og din besked, så længe det er nødvendigt for at svare og eventuelt rette en fejl, og slettes senest tre år efter den seneste udveksling. Retsgrundlag: «B».</p>
    <h2>4. Modtagere</h2>
    <p>Ingen oplysninger sælges, udlejes eller videregives. Adgang har kun hostingudbyderen{GA4_ID && ', Google Ireland Limited for Google Analytics'}{CLARITY_ID && ', Microsoft Ireland Operations Limited for Clarity'}, som databehandlere efter databeskyttelsesforordningens artikel 28. Ingen annoncenetværk er aktive på sitet.</p>
    <h2>5. Overførsler uden for EU/EØS</h2>
    <p>Hostingudbyderens logfiler kan blive behandlet i USA.{GA4_ID && ' Data fra Google Analytics kan blive overført til Google LLC i USA.'}{CLARITY_ID && ' Data fra Clarity kan blive overført til Microsoft Corporation i USA.'} Overførslerne sker på grundlag af EU–U.S. Data Privacy Framework og EU-Kommissionens standardkontraktbestemmelser.</p>
«SITE»    <h2>6. Dine rettigheder</h2>
    <p>Du har ret til indsigt, berigtigelse, sletning, begrænsning, indsigelse og dataportabilitet efter databeskyttelsesforordningens artikel 15-22. Skriv til «MAIL»; vi svarer inden for en måned. Da der ikke findes brugerkonti, har vi som regel ingen oplysninger, der identificerer dig, og det vil vi i så fald oplyse dig om.</p>
    {GA4_ID && (<p>Sådan gør du indsigelse mod besøgsmålingen uden at skrive til os: bloker eller slet cookies i din browsers indstillinger, eller installer <a href="«OPTOUT»" «EXT»>browsertilføjelsen til fravalg af Google Analytics</a>. Sitet fungerer på samme måde.</p>)}
    {CLARITY_ID && (<p>For stabilitetsmålingen: bloker domænet <code>clarity.ms</code> i din browser eller med en indholdsblokering.</p>)}
    <p>Du kan klage til tilsynsmyndigheden: {LEGAL.supervisoryAuthority} (<a href={LEGAL.supervisoryAuthorityUrl} «EXT»>{LEGAL.supervisoryAuthorityUrl}</a>).«AUT»</p>
    <h2>7. Ingen automatiske afgørelser</h2>
    <p>Et beregningsresultat er et skøn, der laves på din anmodning, ud fra dine indtastninger, i din browser. Det har ingen retsvirkning og er ikke en automatisk afgørelse efter databeskyttelsesforordningens artikel 22. Der foretages ingen profilering.</p>
    <p>Se også siden om <a href={route('cookies', lang)}>cookies</a>. Senest opdateret: {LAST_UPDATED}.</p>""",
    cookies="""    <h1>Cookies</h1>
    {GA4_ID ? (<>
    <p>Sitet sætter cookies til besøgsmåling med Google Analytics og kun dem: ingen reklamecookies, ingen cookies fra sociale medier. Behandlingen er beskrevet i detaljer i <a href={route('privacy', lang)}>privatlivspolitikken</a>.</p>
    <h2>Cookies, der sættes</h2>
    <table><thead><tr><th>Navn</th><th>Udbyder</th><th>Formål</th><th>Levetid</th></tr></thead><tbody>
    <tr><td><code>_ga</code></td><td>Google Analytics</td><td>Adskille besøgende ved hjælp af en tilfældig identifikator</td><td>højst 13 måneder (390 dage)</td></tr>
    <tr><td><code>_ga_«ID»</code></td><td>Google Analytics</td><td>Holde styr på det igangværende besøgs status</td><td>højst 13 måneder (390 dage)</td></tr>
    </tbody></table>
    <p>Levetiderne forlænges ikke ved hvert besøg; Googles standard er 2 år, og sitet forkorter den. Formål: besøgsmåling (viste sider, henvisning, enhed, omtrentligt land). IP-adressen anonymiseres: Google Analytics 4 hverken logger eller gemmer den. Ingen reklame og ingen deling til reklameformål: annoncelagring, personaliserede annoncer og Google-signaler er slået fra.</p>
    <p>Udbyder: «GOOGLE», Irland. Data kan blive overført til Google LLC i USA på grundlag af EU–U.S. Data Privacy Framework og EU-Kommissionens standardkontraktbestemmelser. Opbevaring hos Google: 14 måneder. Retsgrundlag: «B».</p>
    <h2>Indsigelse mod disse cookies</h2>
    <p>Bloker eller slet cookies i din browsers indstillinger, eller installer <a href="«OPTOUT»" «EXT»>browsertilføjelsen til fravalg af Google Analytics</a>. Sitet og dets beregnere fungerer på samme måde.</p>
    </>) : (<>
    <p>Sitet <strong>sætter ingen cookies</strong>. Behandlingen er beskrevet i detaljer i <a href={route('privacy', lang)}>privatlivspolitikken</a>.</p>
    </>)}
    {CLARITY_ID && (<><h2>Microsoft Clarity, uden cookies</h2><p>Sidernes stabilitet måles med Microsoft Clarity i cookiefri tilstand: Clarity sætter ingen cookies, hver sidevisning får en engangsidentifikator, og sideindhold og dine indtastninger maskeres. Blokerer du <code>clarity.ms</code>, stopper målingen.</p></>)}
    <h2>Det, du indtaster</h2>
    <p>Beregningerne sker i din browser: det, du indtaster, sendes ikke til nogen server og forsvinder, når du lukker siden.</p>
    <p>Spørgsmål: «MAIL». Senest opdateret: {LAST_UPDATED}.</p>""",
    terms_h2='Personoplysninger og cookies',
    terms_sec="""    {GA4_ID ? (<p>Det, du indtaster i beregnerne, bliver i din browser. Sitet sætter cookies til besøgsmåling med Google Analytics (<code>_ga</code>, <code>_ga_«ID»</code>, højst 13 måneder), uden reklame{CLARITY_ID && '; sidernes stabilitet måles med Microsoft Clarity, uden cookies'}. Detaljer, retsgrundlag og hvordan du gør indsigelse: <a href={route('privacy', lang)}>privatlivspolitik</a> og siden om <a href={route('cookies', lang)}>cookies</a>.</p>) : (<p>Det, du indtaster i beregnerne, bliver i din browser, og sitet sætter ingen cookies{CLARITY_ID && '; sidernes stabilitet måles anonymt med Microsoft Clarity, uden cookies'}. Se <a href={route('privacy', lang)}>privatlivspolitikken</a> og siden om <a href={route('cookies', lang)}>cookies</a>.</p>)}""",
    terms="""    <h1>Juridisk information</h1>
    <p>Oplysninger om udgiveren af {SITE_URL} og vilkårene for brug af sitet.</p>
    <h2>Udgiver</h2>
    <LegalIdentity lang={lang} />
    <p>Ansvarlig for indholdet: {AUTHOR_NAME}, som har ansvaret for det indhold, der offentliggøres på {SITE_URL}.</p>
    <h2>Hostingudbyder</h2>
    <LegalIdentity mode="hosting" lang={lang} />
    <h2>Sitets formål og ingen rådgivning</h2>
    <p>Sitet stiller gratis beregnere og vejledninger til rådighed til orientering. Resultaterne er skøn baseret på de officielle regler og satser, der er angivet på hver side; de udgør hverken personlig rådgivning, en afgørelse eller en forpligtelse fra nogen myndighed. Metode og begrænsninger: <a href={route('method', lang)}>metode</a>.</p>
    <h2>Ansvarsbegrænsning</h2>
    <p>Parametrene opdateres, og beregningerne kontrolleres mod referencetilfælde, uden garanti for, at der ikke er fejl. Udgiveren er ikke ansvarlig for en beslutning, der alene træffes på grundlag af et skøn. Fejl kan indberettes via <a href={route('contact', lang)}>kontaktsiden</a>.</p>
    <h2>Ophavsret</h2>
    <p>Tekster, design og kode tilhører udgiveren; korte citater med et link til den oprindelige side er tilladt.</p>
    <h2>«H2»</h2>
«SEC»
    <h2>Anmeldelse af ulovligt indhold</h2>
    <p>Anmeld ulovligt indhold til «MAIL» med sidens adresse og begrundelsen.</p>
    <h2>Lovvalg</h2>
    <p>Fransk ret finder anvendelse. Kan en tvist ikke løses i mindelighed, er domstolene i {LEGAL.jurisdiction} kompetente. Senest opdateret: {LAST_UPDATED}.</p>""",
)

T_NORD['fi'] = dict(
    bc=dict(privacy='Tietosuoja', cookies='Evästeet', terms='Oikeudelliset tiedot'),
    title=dict(privacy='Tietosuojaseloste', cookies='Evästeet', terms='Oikeudelliset tiedot'),
    desc=dict(
        privacy_ga='Kävijämittaus Google Analyticsilla ja evästeillä, ei mainontaa; syötteet pysyvät selaimessa; palvelinlokit; oikeutesi ja valvontaviranomainen.',
        privacy_no='Syöttämäsi tiedot pysyvät selaimessa, ei evästeitä, palvelinlokit: miten sivusto käsittelee henkilötietoja, oikeutesi ja valvontaviranomainen.',
        cookies_ga='Google Analyticsin kävijämittausevästeet eikä muita: nimet, käyttötarkoitus, enintään 13 kuukauden voimassaolo, palveluntarjoaja ja vastustaminen.',
        cookies_no='Sivusto ei käytä lainkaan evästeitä: syöttämäsi tiedot pysyvät selaimessasi, eikä laitteellesi tallenneta mitään käynnin aikana.',
        terms='Julkaisija, sisällöstä vastaava, palvelintarjoaja, ei neuvontaa, immateriaalioikeudet, henkilötiedot ja sovellettava laki tällä sivustolla.'),
    base='julkaisijan oikeutettu etu (tietosuoja-asetuksen 6 artiklan 1 kohdan f alakohta«BASE»)',
    privacy="""    <h1>Tietosuojaseloste</h1>
    <p>Tällä sivulla kuvataan {SITE_URL}-sivuston käyttöön liittyvä henkilötietojen käsittely tietosuoja-asetuksen (EU) 2016/679 (GDPR) 12–14 artiklan«LOI» mukaisesti.</p>
    <h2>1. Rekisterinpitäjä</h2>
    <LegalIdentity lang={lang} />
    <p>Tietojasi koskevat kysymykset: «MAIL». Tietosuojavastaavaa ei ole nimetty, koska tietosuoja-asetuksen 37 artiklan edellytykset eivät täyty.</p>
    <h2>2. Syöttämäsi tiedot pysyvät selaimessasi</h2>
    <p>Sivuston laskelmat suoritetaan selaimessasi. Syöttämiäsi summia, päivämääriä ja tilannettasi koskevia tietoja <strong>ei lähetetä millekään palvelimelle</strong>, niitä ei tallenneta minnekään eikä niitä liitetä mihinkään tunnisteeseen. Sivusto ei pyydä käyttäjätiliä, nimeä eikä sähköpostiosoitetta. Jakolinkki sisältää syöttämäsi tiedot sivun osoitteessa: lähetä se vain valitsemillesi henkilöille.</p>
    <h2>3. Käsittelytoimet</h2>
    <h3>Palvelintarjoajan yhteyslokit</h3>
    <p>Palvelintarjoaja tallentaa jokaisesta pyynnöstä IP-osoitteen, päivämäärän ja kellonajan, pyydetyn sivun, selaimen ja viittaavan sivun. Käyttötarkoitus: palvelun tietoturva ja vikojen selvittäminen. Oikeusperuste: «B». Säilytysaika: palvelintarjoajan oman käytännön mukainen.</p>
    {GA4_ID ? (<>
    <h3>Kävijämittaus Google Analyticsilla</h3>
    <p>Sivusto käyttää Google Analytics 4:ää käyntien laskemiseen ja sen selvittämiseen, mistä sivuista on hyötyä: katsotut sivut, viittaava sivu, käynnin kesto, laitteen ja selaimen tyyppi sekä likimääräinen maa ja kaupunki. Tätä varten Google Analytics tallentaa päätelaitteellesi kaksi evästettä: <code>_ga</code>, joka erottaa kävijät toisistaan satunnaisen tunnisteen avulla, ja <code>_ga_«ID»</code>, joka säilyttää käynnin tilan. Niiden voimassaoloaika on asetettu enintään 13 kuukauteen (390 päivää), eikä sitä pidennetä jokaisella käynnillä; Googlen oletus on 2 vuotta.</p>
    <p>IP-osoite anonymisoidaan: Google Analytics 4 ei kirjaa eikä säilytä sitä, vaan käyttää sitä ainoastaan keruuhetkellä likimääräisen maan ja kaupungin päättelemiseen. Google Analyticsiin lähetettävästä sivun osoitteesta poistetaan parametrit, joten jakolinkin sisältämät tiedot eivät välity. Sivustolla ei näytetä mainoksia: mainosten tallennus, mainontaan liittyvät käyttäjätiedot, mainosten personointi ja Google-signaalit on poistettu käytöstä, eikä mittaustietoja jaeta yhdellekään mainostajalle.</p>
    <p>Käyttötarkoitus: kävijämittaus. Oikeusperuste: «B». Palveluntarjoaja: «GOOGLE», Irlanti. Säilytys Googlella: 14 kuukautta käynti- ja tunnistetason tiedoille, minkä jälkeen ne poistetaan; jäljelle jää vain anonyymeja kokonaismääriä.</p>
    </>) : (<>
    <h3>Ei kävijämittausta</h3>
    <p>Sivusto ei käytä evästeitä eikä analytiikka- tai mainostyökaluja.</p>
    </>)}
    {CLARITY_ID && (<>
    <h3>Tekninen vakauden seuranta Microsoft Clarityllä ilman evästeitä</h3>
    <p>Virheiden, hitaiden sivujen ja reagoimattomien painikkeiden havaitsemiseksi sivusto käyttää Microsoft Clarityä evästeettömässä tilassa: Clarity ei tallenna evästeitä, jokainen sivun katselu saa oman tunnisteensa, ja sivujen teksti sekä syöttämäsi tiedot peitetään. Clarity vastaanottaa sivun rakenteen, napsautukset, vierityksen, laitetyypin, latausajat ja virheet. Käyttötarkoitus: sivuston vakaus. Oikeusperuste: «B». Palveluntarjoaja: «MS», Irlanti. Säilytys: 30 päivää sivutallenteille, enintään 13 kuukautta yhdistetyille tiedoille.</p>
    </>)}
    <h3>Meille lähettämäsi viestit</h3>
    <p>Jos kirjoitat yhteysosoitteeseen, sähköpostiosoitettasi ja viestiäsi säilytetään niin kauan kuin vastaaminen ja tarvittaessa virheen korjaaminen edellyttävät, ja ne poistetaan viimeistään kolmen vuoden kuluttua viimeisestä yhteydenpidosta. Oikeusperuste: «B».</p>
    <h2>4. Vastaanottajat</h2>
    <p>Tietoja ei myydä, vuokrata eikä luovuteta eteenpäin. Tietoihin on pääsy vain palvelintarjoajalla{GA4_ID && ', Google Ireland Limitedillä Google Analyticsin osalta'}{CLARITY_ID && ', Microsoft Ireland Operations Limitedillä Clarityn osalta'}, jotka toimivat tietosuoja-asetuksen 28 artiklassa tarkoitettuina henkilötietojen käsittelijöinä. Sivustolla ei toimi mainosverkostoja.</p>
    <h2>5. Siirrot EU:n ja ETA:n ulkopuolelle</h2>
    <p>Palvelintarjoajan lokitietoja voidaan käsitellä Yhdysvalloissa.{GA4_ID && ' Google Analyticsin tietoja voidaan siirtää Google LLC:lle Yhdysvaltoihin.'}{CLARITY_ID && ' Clarityn tietoja voidaan siirtää Microsoft Corporationille Yhdysvaltoihin.'} Siirrot perustuvat EU–U.S. Data Privacy Framework -järjestelyyn ja Euroopan komission vakiosopimuslausekkeisiin.</p>
«SITE»    <h2>6. Oikeutesi</h2>
    <p>Sinulla on tietosuoja-asetuksen 15–22 artiklassa säädetyt oikeudet: oikeus saada pääsy tietoihin, oikeus tietojen oikaisemiseen, poistamiseen ja käsittelyn rajoittamiseen, vastustamisoikeus sekä oikeus siirtää tiedot järjestelmästä toiseen. Kirjoita osoitteeseen «MAIL»; vastaamme kuukauden kuluessa. Koska käyttäjätilejä ei ole, meillä ei yleensä ole sinut tunnistavia tietoja, ja kerromme sen silloin sinulle.</p>
    {GA4_ID && (<p>Voit vastustaa kävijämittausta kirjoittamatta meille: estä tai poista evästeet selaimesi asetuksista tai asenna <a href="«OPTOUT»" «EXT»>Google Analyticsin käytöstä poistamisen selainlaajennus</a>. Sivusto toimii silloin samalla tavalla.</p>)}
    {CLARITY_ID && (<p>Vakauden seuranta: estä verkkotunnus <code>clarity.ms</code> selaimessasi tai sisällön estotyökalulla.</p>)}
    <p>Voit tehdä valituksen valvontaviranomaiselle: {LEGAL.supervisoryAuthority} (<a href={LEGAL.supervisoryAuthorityUrl} «EXT»>{LEGAL.supervisoryAuthorityUrl}</a>).«AUT»</p>
    <h2>7. Ei automaattisia päätöksiä</h2>
    <p>Laskelman tulos on arvio, joka tehdään pyynnöstäsi syöttämiesi tietojen perusteella selaimessasi. Sillä ei ole oikeusvaikutuksia, eikä se ole tietosuoja-asetuksen 22 artiklassa tarkoitettu automaattinen päätös. Profilointia ei tehdä.</p>
    <p>Katso myös sivu <a href={route('cookies', lang)}>evästeet</a>. Päivitetty viimeksi: {LAST_UPDATED}.</p>""",
    cookies="""    <h1>Evästeet</h1>
    {GA4_ID ? (<>
    <p>Sivusto käyttää Google Analyticsin kävijämittausevästeitä ja vain niitä. Käsittelyn yksityiskohdat ovat <a href={route('privacy', lang)}>tietosuojaselosteessa</a>.</p>
    <h2>Käytetyt evästeet</h2>
    <table><thead><tr><th>Nimi</th><th>Palveluntarjoaja</th><th>Käyttötarkoitus</th><th>Voimassaoloaika</th></tr></thead><tbody>
    <tr><td><code>_ga</code></td><td>Google Analytics</td><td>Erottaa kävijät toisistaan satunnaisen tunnisteen avulla</td><td>enintään 13 kuukautta (390 päivää)</td></tr>
    <tr><td><code>_ga_«ID»</code></td><td>Google Analytics</td><td>Säilyttää meneillään olevan käynnin tilan</td><td>enintään 13 kuukautta (390 päivää)</td></tr>
    </tbody></table>
    <p>Voimassaoloaikoja ei pidennetä jokaisella käynnillä; Googlen oletus on 2 vuotta, ja sivusto lyhentää sitä. Käyttötarkoitus: kävijämittaus (katsotut sivut, viittaava sivu, laite, likimääräinen maa). IP-osoite anonymisoidaan: Google Analytics 4 ei kirjaa eikä säilytä sitä. Ei mainontaa eikä tietojen jakamista mainontaan: mainosten tallennus, mainosten personointi ja Google-signaalit on poistettu käytöstä.</p>
    <p>Palveluntarjoaja: «GOOGLE», Irlanti. Tietoja voidaan siirtää Google LLC:lle Yhdysvaltoihin EU–U.S. Data Privacy Framework -järjestelyn ja Euroopan komission vakiosopimuslausekkeiden perusteella. Säilytys Googlella: 14 kuukautta. Oikeusperuste: «B».</p>
    <h2>Evästeiden vastustaminen</h2>
    <p>Estä tai poista evästeet selaimesi asetuksista tai asenna <a href="«OPTOUT»" «EXT»>Google Analyticsin käytöstä poistamisen selainlaajennus</a>. Sivusto ja sen laskurit toimivat silloin samalla tavalla.</p>
    </>) : (<>
    <p>Sivusto <strong>ei käytä evästeitä</strong>. Käsittelyn yksityiskohdat ovat <a href={route('privacy', lang)}>tietosuojaselosteessa</a>.</p>
    </>)}
    {CLARITY_ID && (<><h2>Microsoft Clarity ilman evästeitä</h2><p>Sivujen vakautta seurataan Microsoft Clarityllä evästeettömässä tilassa: Clarity ei tallenna evästeitä, jokainen sivun katselu saa kertakäyttöisen tunnisteen, ja sivujen sisältö sekä syöttämäsi tiedot peitetään. Verkkotunnuksen <code>clarity.ms</code> estäminen lopettaa seurannan.</p></>)}
    <h2>Syöttämäsi tiedot</h2>
    <p>Laskelmat tehdään selaimessasi: syöttämiäsi tietoja ei lähetetä millekään palvelimelle, ja ne häviävät, kun suljet sivun.</p>
    <p>Kysymykset: «MAIL». Päivitetty: {LAST_UPDATED}.</p>""",
    terms_h2='Henkilötiedot ja evästeet',
    terms_sec="""    {GA4_ID ? (<p>Laskureihin syöttämäsi tiedot pysyvät selaimessasi. Sivusto käyttää Google Analyticsin kävijämittausevästeitä (<code>_ga</code>, <code>_ga_«ID»</code>, enintään 13 kuukautta) ilman mainontaa{CLARITY_ID && '; sivujen vakautta seurataan Microsoft Clarityllä ilman evästeitä'}. Yksityiskohdat, oikeusperuste ja vastustamisen keinot: <a href={route('privacy', lang)}>tietosuojaseloste</a> ja sivu <a href={route('cookies', lang)}>evästeet</a>.</p>) : (<p>Laskureihin syöttämäsi tiedot pysyvät selaimessasi, eikä sivusto käytä evästeitä{CLARITY_ID && '; sivujen vakautta seurataan anonyymisti Microsoft Clarityllä ilman evästeitä'}. Katso <a href={route('privacy', lang)}>tietosuojaseloste</a> ja sivu <a href={route('cookies', lang)}>evästeet</a>.</p>)}""",
    terms="""    <h1>Oikeudelliset tiedot</h1>
    <p>Tietoja {SITE_URL}-sivuston julkaisijasta ja käyttöehdoista.</p>
    <h2>Julkaisija</h2>
    <LegalIdentity lang={lang} />
    <p>Sisällöstä vastaava henkilö: {AUTHOR_NAME}, joka vastaa {SITE_URL}-sivustolla julkaistusta sisällöstä.</p>
    <h2>Palvelintarjoaja</h2>
    <LegalIdentity mode="hosting" lang={lang} />
    <h2>Sivuston tarkoitus, ei neuvontaa</h2>
    <p>Sivusto tarjoaa maksuttomia laskureita ja oppaita tiedoksi. Tulokset ovat arvioita, jotka perustuvat kullakin sivulla mainittuihin virallisiin säännöksiin ja taulukoihin; ne eivät ole henkilökohtaista neuvontaa, päätös eivätkä viranomaisen sitoumus. Menetelmä ja rajoitukset: <a href={route('method', lang)}>menetelmä</a>.</p>
    <h2>Vastuunrajoitus</h2>
    <p>Parametrit päivitetään ja laskelmat tarkistetaan vertailutapauksilla, mutta virheettömyyttä ei taata. Julkaisija ei vastaa päätöksestä, joka on tehty pelkän arvion perusteella. Ilmoita virheistä <a href={route('contact', lang)}>yhteydenottosivun</a> kautta.</p>
    <h2>Immateriaalioikeudet</h2>
    <p>Tekstit, ulkoasu ja koodi kuuluvat julkaisijalle; lyhyet lainaukset ovat sallittuja, kun niissä on linkki alkuperäiselle sivulle.</p>
    <h2>«H2»</h2>
«SEC»
    <h2>Lainvastaisesta sisällöstä ilmoittaminen</h2>
    <p>Ilmoita lainvastaisesta sisällöstä osoitteeseen «MAIL» ja mainitse sivun osoite ja syy.</p>
    <h2>Sovellettava laki</h2>
    <p>Sovelletaan Ranskan lakia. Jos asiaa ei saada ratkaistua sovinnollisesti, toimivaltaisia ovat tuomioistuimet paikkakunnalla {LEGAL.jurisdiction}. Päivitetty: {LAST_UPDATED}.</p>""",
)

# Titres H2 « données personnelles / cookies » (à joindre aux alternatives de SECTION_DONNEES, re.I).
SECTION_NORD = r'personuppgifter|kakor|personopplysninger|informasjonskapsler|personoplysninger|henkilötiedot|evästeet'

# Italien et coréen pour scripts/gen-legal-pages.py : même forme que REG, T['en'] et SECTION_DONNEES.
# Apostrophe typographique (’) partout dans les textes : ils passent aussi dans des chaînes JS.

REG_ITKO = {
    'it': {
        'IT': dict(loi=' e del Codice in materia di protezione dei dati personali (d.lgs. 30 giugno 2003, n. 196, come modificato dal d.lgs. 10 agosto 2018, n. 101)',
                   base='',
                   aut=' In Italia potete proporre reclamo anche al Garante per la protezione dei dati personali.'),
        'CH': dict(loi=' e, per i visitatori in Svizzera, della legge federale sulla protezione dei dati (revLPD)',
                   base=' e art. 31 cpv. 1 revLPD, interesse preponderante',
                   aut=' In Svizzera potete rivolgervi anche all’Incaricato federale della protezione dei dati e della trasparenza (IFPDT).'),
        '': dict(loi='', base='', aut=''),
    },
    'ko': {
        # base vide à dessein : la PIPA n'a pas d'équivalent sûr de l'art. 6-1 f cité ici sans avis d'un juriste coréen.
        'KR': dict(loi=' 및 대한민국 이용자에 대해서는 「개인정보 보호법」',
                   base='',
                   aut=' 대한민국에서는 개인정보보호위원회(PIPC) 또는 한국인터넷진흥원 개인정보침해 신고센터(privacy.kisa.or.kr, ☎ 118)에도 문의하실 수 있습니다.'),
        '': dict(loi='', base='', aut=''),
    },
}

T_ITKO = {}

T_ITKO['it'] = dict(
    bc=dict(privacy='Privacy', cookies='Cookie', terms='Note legali'),
    title=dict(privacy='Informativa sulla privacy', cookies='Cookie', terms='Note legali'),
    desc=dict(
        privacy_ga='Misurazione del pubblico con Google Analytics e cookie, senza pubblicità; dati inseriti nel browser; log dell’hosting; diritti e autorità di controllo.',
        privacy_no='Dati inseriti tenuti nel browser, nessun cookie, log dell’hosting: i trattamenti di dati del sito, i vostri diritti e l’autorità di controllo competente.',
        cookies_ga='Cookie di misurazione del pubblico di Google Analytics e nient’altro: nomi, finalità, durata massima di 13 mesi, fornitore e come opporvi.',
        cookies_no='Il sito non installa alcun cookie: ciò che inserite resta nel vostro browser e sul vostro dispositivo non viene conservato nulla.',
        terms='Editore, responsabile dei contenuti, hosting, nessuna consulenza, proprietà intellettuale, dati personali e legge applicabile del sito.'),
    base='il legittimo interesse del titolare del trattamento (art. 6, paragrafo 1, lettera f, del GDPR«BASE»)',
    privacy="""    <h1>Informativa sulla privacy</h1>
    <p>Questa pagina descrive i trattamenti di dati personali legati all’uso di {SITE_URL}, ai sensi degli articoli da 12 a 14 del Regolamento (UE) 2016/679 (GDPR)«LOI».</p>
    <h2>1. Titolare del trattamento</h2>
    <LegalIdentity lang={lang} />
    <p>Per qualsiasi domanda sui vostri dati: «MAIL». Non è stato designato un responsabile della protezione dei dati, poiché non ricorrono le condizioni dell’articolo 37 del GDPR.</p>
    <h2>2. Ciò che inserite resta nel vostro browser</h2>
    <p>I calcoli del sito sono eseguiti dal vostro browser. Gli importi, le date e le situazioni che inserite <strong>non vengono inviati ad alcun server</strong>, non sono collegati ad alcun identificativo e restano nel vostro browser, che può ricordarli da una pagina all’altra. Il sito non chiede né account, né nome, né indirizzo e-mail. Un link di condivisione riporta i dati inseriti nell’indirizzo della pagina: inviatelo solo alle persone che scegliete.</p>
    <h2>3. Trattamenti effettuati</h2>
    <h3>Log di accesso del fornitore di hosting</h3>
    <p>A ogni richiesta, il fornitore di hosting registra l’indirizzo IP, la data e l’ora, la pagina richiesta, il browser e la pagina di provenienza. Finalità: sicurezza del servizio e diagnosi dei guasti. Base giuridica: «B». Durata: quella stabilita dalla politica del fornitore di hosting.</p>
    {GA4_ID ? (<>
    <h3>Misurazione del pubblico con Google Analytics</h3>
    <p>Il sito utilizza Google Analytics 4 per contare le visite e capire quali pagine sono utili: pagine viste, pagina di provenienza, durata della visita, tipo di dispositivo e di browser, paese e città approssimativi. A tal fine Google Analytics installa due cookie sul vostro dispositivo: <code>_ga</code>, che distingue i visitatori tramite un identificativo casuale, e <code>_ga_«ID»</code>, che conserva lo stato della visita. La loro durata è impostata a 13 mesi al massimo (390 giorni) e non viene prolungata a ogni visita; l’impostazione predefinita di Google è di 2 anni.</p>
    <p>L’indirizzo IP è anonimizzato: Google Analytics 4 non lo registra né lo conserva, e lo usa solo al momento della raccolta per ricavare un paese e una città approssimativi. L’indirizzo della pagina inviato a Google Analytics è privo dei suoi parametri: i dati inseriti in un link di condivisione non vi compaiono. Il sito non mostra pubblicità: l’archiviazione pubblicitaria, i dati utente per la pubblicità, la personalizzazione degli annunci e Google Signals sono disattivati, e i dati di misurazione non sono condivisi con alcun inserzionista.</p>
    <p>Finalità: misurazione del pubblico. Base giuridica: «B». Fornitore: «GOOGLE», Irlanda. Conservazione presso Google: 14 mesi per i dati a livello di visita e di identificativo, poi cancellazione; restano solo totali anonimi.</p>
    </>) : (<>
    <h3>Nessuna misurazione del pubblico</h3>
    <p>Il sito non installa alcun cookie e non utilizza alcuno strumento di analisi o di pubblicità.</p>
    </>)}
    {CLARITY_ID && (<>
    <h3>Monitoraggio tecnico della stabilità con Microsoft Clarity, senza cookie</h3>
    <p>Per individuare errori, pagine lente e pulsanti che non rispondono, il sito utilizza Microsoft Clarity in modalità senza cookie: Clarity non installa alcun cookie, ogni pagina vista riceve un proprio identificativo, e il testo delle pagine e i dati che inserite sono mascherati. Clarity riceve la struttura della pagina, i clic, lo scorrimento, il tipo di dispositivo, i tempi di caricamento e gli errori. Finalità: stabilità del sito. Base giuridica: «B». Fornitore: «MS», Irlanda. Conservazione: 30 giorni per le registrazioni delle pagine, 13 mesi al massimo per i dati aggregati.</p>
    </>)}
    <h3>Messaggi che ci inviate</h3>
    <p>Se scrivete all’indirizzo di contatto, il vostro indirizzo e-mail e il vostro messaggio sono conservati per il tempo necessario a rispondervi e, se del caso, a correggere un errore, poi cancellati al più tardi tre anni dopo l’ultimo scambio. Base giuridica: «B».</p>
    <h2>4. Destinatari</h2>
    <p>Nessun dato viene venduto, noleggiato o ceduto. Vi hanno accesso solo il fornitore di hosting{GA4_ID && ', Google Ireland Limited per Google Analytics'}{CLARITY_ID && ', Microsoft Ireland Operations Limited per Clarity'}, in qualità di responsabili del trattamento ai sensi dell’articolo 28 del GDPR. Nessuna concessionaria pubblicitaria opera sul sito.</p>
    <h2>5. Trasferimenti al di fuori dell’Unione europea</h2>
    <p>I log del fornitore di hosting possono essere trattati negli Stati Uniti.{GA4_ID && ' I dati di Google Analytics possono essere trasferiti a Google LLC, negli Stati Uniti.'}{CLARITY_ID && ' I dati di Clarity possono essere trasferiti a Microsoft Corporation, negli Stati Uniti.'} Questi trasferimenti si basano sul quadro UE-USA per la protezione dei dati (EU–U.S. Data Privacy Framework) e sulle clausole contrattuali tipo della Commissione europea.</p>
«SITE»    <h2>6. I vostri diritti</h2>
    <p>Avete i diritti di accesso, rettifica, cancellazione, limitazione, opposizione e portabilità previsti dagli articoli da 15 a 22 del GDPR. Scrivete a «MAIL»; rispondiamo entro un mese. Senza account utente, di solito non deteniamo dati che vi identifichino: in tal caso ve lo diremo.</p>
    {GA4_ID && (<p>Per opporvi alla misurazione del pubblico senza scriverci: bloccate o cancellate i cookie nelle impostazioni del browser, oppure installate il <a href="«OPTOUT»" «EXT»>componente aggiuntivo del browser per la disattivazione di Google Analytics</a>. Il sito funziona allo stesso modo.</p>)}
    {CLARITY_ID && (<p>Per il monitoraggio della stabilità: bloccate il dominio <code>clarity.ms</code> nel browser o con un blocco dei contenuti.</p>)}
    <p>Potete proporre reclamo all’autorità di controllo: {LEGAL.supervisoryAuthority} (<a href={LEGAL.supervisoryAuthorityUrl} «EXT»>{LEGAL.supervisoryAuthorityUrl}</a>).«AUT»</p>
    <h2>7. Nessuna decisione automatizzata</h2>
    <p>Il risultato di un calcolo è una stima prodotta su vostra richiesta, a partire dai dati che inserite, nel vostro browser. Non produce alcun effetto giuridico e non è una decisione automatizzata ai sensi dell’articolo 22 del GDPR. Non viene effettuata alcuna profilazione.</p>
    <p>Vedere anche la pagina <a href={route('cookies', lang)}>cookie</a>. Ultimo aggiornamento: {LAST_UPDATED}.</p>""",
    cookies="""    <h1>Cookie</h1>
    {GA4_ID ? (<>
    <p>Il sito installa cookie di misurazione del pubblico di Google Analytics, e solo quelli: nessun cookie pubblicitario, nessun cookie di social network. I dettagli dei trattamenti sono nell’<a href={route('privacy', lang)}>informativa sulla privacy</a>.</p>
    <h2>Cookie installati</h2>
    <table><thead><tr><th>Nome</th><th>Fornitore</th><th>Finalità</th><th>Durata</th></tr></thead><tbody>
    <tr><td><code>_ga</code></td><td>Google Analytics</td><td>Distinguere i visitatori tramite un identificativo casuale</td><td>13 mesi al massimo (390 giorni)</td></tr>
    <tr><td><code>_ga_«ID»</code></td><td>Google Analytics</td><td>Conservare lo stato della visita in corso</td><td>13 mesi al massimo (390 giorni)</td></tr>
    </tbody></table>
    <p>Queste durate non vengono prolungate a ogni visita; l’impostazione predefinita di Google è di 2 anni e il sito la riduce. Finalità: misurazione del pubblico (pagine viste, provenienza, dispositivo, paese approssimativo). L’indirizzo IP è anonimizzato: Google Analytics 4 non lo registra né lo conserva. Nessuna pubblicità e nessuna condivisione pubblicitaria: l’archiviazione pubblicitaria, la personalizzazione degli annunci e Google Signals sono disattivati.</p>
    <p>Fornitore: «GOOGLE», Irlanda. I dati possono essere trasferiti a Google LLC, negli Stati Uniti, sulla base dell’EU–U.S. Data Privacy Framework e delle clausole contrattuali tipo della Commissione europea. Conservazione presso Google: 14 mesi. Base giuridica: «B».</p>
    <h2>Opporsi a questi cookie</h2>
    <p>Bloccate o cancellate i cookie nelle impostazioni del browser, oppure installate il <a href="«OPTOUT»" «EXT»>componente aggiuntivo del browser per la disattivazione di Google Analytics</a>. Il sito e i suoi calcolatori funzionano allo stesso modo.</p>
    </>) : (<>
    <p>Il sito <strong>non installa alcun cookie</strong>. I dettagli dei trattamenti sono nell’<a href={route('privacy', lang)}>informativa sulla privacy</a>.</p>
    </>)}
    {CLARITY_ID && (<><h2>Microsoft Clarity, senza cookie</h2><p>La stabilità delle pagine è monitorata con Microsoft Clarity in modalità senza cookie: Clarity non installa alcun cookie, ogni pagina vista riceve un identificativo monouso, e il contenuto delle pagine e i dati che inserite sono mascherati. Bloccare <code>clarity.ms</code> lo disattiva.</p></>)}
    <h2>Ciò che inserite</h2>
    <p>I calcoli avvengono nel vostro browser: ciò che inserite non viene inviato ad alcun server; il browser può ricordarlo da una pagina all’altra e si elimina cancellando i dati del sito.</p>
    <p>Domande: «MAIL». Ultimo aggiornamento: {LAST_UPDATED}.</p>""",
    terms_h2='Dati personali e cookie',
    terms_sec="""    {GA4_ID ? (<p>Ciò che inserite nei calcolatori resta nel vostro browser. Il sito installa cookie di misurazione del pubblico di Google Analytics (<code>_ga</code>, <code>_ga_«ID»</code>, 13 mesi al massimo), senza pubblicità{CLARITY_ID && '; la stabilità delle pagine è monitorata con Microsoft Clarity, senza cookie'}. Dettagli, base giuridica e come opporvi: <a href={route('privacy', lang)}>informativa sulla privacy</a> e pagina <a href={route('cookies', lang)}>cookie</a>.</p>) : (<p>Ciò che inserite nei calcolatori resta nel vostro browser e il sito non installa alcun cookie{CLARITY_ID && '; la stabilità delle pagine è monitorata in forma anonima con Microsoft Clarity, senza cookie'}. Vedere l’<a href={route('privacy', lang)}>informativa sulla privacy</a> e la pagina <a href={route('cookies', lang)}>cookie</a>.</p>)}""",
    terms="""    <h1>Note legali</h1>
    <p>Informazioni sul gestore e condizioni d’uso di {SITE_URL}.</p>
    <h2>Editore</h2>
    <LegalIdentity lang={lang} />
    <p>Responsabile dei contenuti: {AUTHOR_NAME}, responsabile dei contenuti pubblicati su {SITE_URL}.</p>
    <h2>Hosting</h2>
    <LegalIdentity mode="hosting" lang={lang} />
    <h2>Scopo del sito e nessuna consulenza</h2>
    <p>Il sito offre gratuitamente calcolatori e guide a scopo informativo. I risultati sono stime basate sulle norme e sulle aliquote ufficiali citate in ogni pagina; non costituiscono né una consulenza personalizzata, né una decisione, né un impegno di alcuna autorità. Metodo e limiti: <a href={route('method', lang)}>metodo</a>.</p>
    <h2>Limitazione di responsabilità</h2>
    <p>I parametri sono aggiornati e i calcoli verificati su casi di riferimento, senza garanzia di assenza di errori. L’editore non risponde di decisioni prese sulla sola base di una stima. Gli errori si segnalano tramite la <a href={route('contact', lang)}>pagina contatti</a>.</p>
    <h2>Proprietà intellettuale</h2>
    <p>Testi, grafica e codice appartengono all’editore; le brevi citazioni sono consentite con un link alla pagina originale.</p>
    <h2>«H2»</h2>
«SEC»
    <h2>Segnalazione di contenuti</h2>
    <p>I contenuti illeciti si segnalano a «MAIL», indicando l’indirizzo della pagina e il motivo.</p>
    <h2>Legge applicabile</h2>
    <p>Legge francese. In mancanza di una soluzione amichevole, sono competenti i giudici di {LEGAL.jurisdiction}. Ultimo aggiornamento: {LAST_UPDATED}.</p>""",
)

T_ITKO['ko'] = dict(
    bc=dict(privacy='개인정보처리방침', cookies='쿠키', terms='법적 고지'),
    title=dict(privacy='개인정보처리방침', cookies='쿠키', terms='법적 고지'),
    desc=dict(
        privacy_ga='쿠키를 사용하는 Google Analytics 방문자 측정(광고 없음), 브라우저에만 남는 입력값, 호스팅 업체 로그, 이용자의 권리와 감독기관을 안내합니다.',
        privacy_no='브라우저에만 남는 입력값, 쿠키 미사용, 호스팅 업체 로그 등 이 사이트의 개인정보 처리와 이용자의 권리, 감독기관을 안내합니다.',
        cookies_ga='Google Analytics 방문자 측정 쿠키만 사용합니다. 쿠키 이름, 목적, 최대 13개월의 보존 기간, 제공자와 거부 방법을 안내합니다.',
        cookies_no='이 사이트는 쿠키를 저장하지 않습니다. 입력하신 내용은 브라우저에만 남으며 기기에 아무것도 저장되지 않습니다.',
        terms='운영자, 콘텐츠 책임자, 호스팅 업체, 자문 아님, 지식재산권, 개인정보 및 준거법 등 이 사이트의 법적 고지입니다.'),
    base='운영자의 정당한 이익(GDPR 제6조 제1항 f호«BASE»)',
    privacy="""    <h1>개인정보처리방침</h1>
    <p>이 페이지는 {SITE_URL} 이용과 관련된 개인정보 처리를 규정(EU) 2016/679(GDPR) 제12조~제14조«LOI»에 따라 설명합니다.</p>
    <h2>1. 개인정보처리자</h2>
    <LegalIdentity lang={lang} />
    <p>개인정보에 관한 문의: «MAIL». GDPR 제37조의 요건에 해당하지 않으므로 개인정보 보호책임자(DPO)를 지정하지 않았습니다.</p>
    <h2>2. 입력하신 내용은 브라우저에만 남습니다</h2>
    <p>이 사이트의 계산은 이용자의 브라우저에서 실행됩니다. 입력하신 금액, 날짜, 상황은 <strong>어떤 서버로도 전송되지 않으며</strong>, 어디에도 저장되지 않고, 어떤 식별자와도 연결되지 않습니다. 이 사이트는 계정, 이름, 이메일 주소를 요구하지 않습니다. 공유 링크에는 입력하신 내용이 페이지 주소에 담기므로, 원하는 사람에게만 보내십시오.</p>
    <h2>3. 처리 내용</h2>
    <h3>호스팅 업체의 접속 로그</h3>
    <p>호스팅 업체는 요청마다 IP 주소, 날짜와 시간, 요청한 페이지, 브라우저, 이전 페이지를 기록합니다. 목적: 서비스 보안 및 장애 진단. 법적 근거: «B». 보존 기간: 호스팅 업체의 정책에 따릅니다.</p>
    {GA4_ID ? (<>
    <h3>Google Analytics를 이용한 방문자 측정</h3>
    <p>이 사이트는 방문 수를 세고 어떤 페이지가 유용한지 파악하기 위해 Google Analytics 4를 사용합니다. 수집 항목은 조회한 페이지, 이전 페이지, 방문 시간, 기기 및 브라우저 유형, 대략적인 국가와 도시입니다. 이를 위해 Google Analytics는 이용자의 기기에 두 개의 쿠키를 저장합니다. <code>_ga</code>는 무작위 식별자로 방문자를 구분하고, <code>_ga_«ID»</code>는 방문 상태를 유지합니다. 보존 기간은 최대 13개월(390일)로 설정되어 있으며 방문할 때마다 연장되지 않습니다. Google의 기본 설정은 2년입니다.</p>
    <p>IP 주소는 익명 처리됩니다. Google Analytics 4는 IP 주소를 기록하거나 보관하지 않으며, 수집 시점에 대략적인 국가와 도시를 파악하는 데에만 사용합니다. Google Analytics로 전송되는 페이지 주소에서는 매개변수가 제거되므로 공유 링크에 담긴 입력값은 포함되지 않습니다. 이 사이트는 광고를 게재하지 않습니다. 광고 저장, 광고 사용자 데이터, 광고 개인 최적화 및 Google 신호는 비활성화되어 있으며, 측정 데이터는 어떤 광고주와도 공유되지 않습니다.</p>
    <p>목적: 방문자 측정. 법적 근거: «B». 제공자: «GOOGLE», 아일랜드. Google의 보존 기간: 방문 및 식별자 수준 데이터는 14개월 후 삭제되며, 익명 합계만 남습니다.</p>
    </>) : (<>
    <h3>방문자 측정 없음</h3>
    <p>이 사이트는 쿠키를 저장하지 않으며 분석 도구나 광고 도구를 사용하지 않습니다.</p>
    </>)}
    {CLARITY_ID && (<>
    <h3>Microsoft Clarity를 이용한 기술적 안정성 측정(쿠키 없음)</h3>
    <p>오류, 느린 페이지, 반응하지 않는 버튼을 찾기 위해 이 사이트는 Microsoft Clarity를 쿠키 없는 모드로 사용합니다. Clarity는 쿠키를 저장하지 않고, 페이지 조회마다 별도의 식별자가 부여되며, 페이지 텍스트와 입력하신 내용은 가려집니다. Clarity는 페이지 구조, 클릭, 스크롤, 기기 유형, 로딩 시간, 오류를 수신합니다. 목적: 사이트 안정성. 법적 근거: «B». 제공자: «MS», 아일랜드. 보존 기간: 페이지 기록은 30일, 집계 데이터는 최대 13개월입니다.</p>
    </>)}
    <h3>보내 주신 메시지</h3>
    <p>연락처 주소로 메일을 보내시면, 이메일 주소와 메시지는 답변하고 필요한 경우 오류를 수정하는 데 필요한 기간 동안 보관한 뒤, 마지막 연락일로부터 늦어도 3년 이내에 삭제합니다. 법적 근거: «B».</p>
    <h2>4. 수령인</h2>
    <p>어떤 데이터도 판매, 대여 또는 양도하지 않습니다. 데이터에 접근할 수 있는 곳은 호스팅 업체{GA4_ID && ', Google Analytics의 Google Ireland Limited'}{CLARITY_ID && ', Clarity의 Microsoft Ireland Operations Limited'}뿐이며, 이들은 GDPR 제28조에 따른 수탁처리자입니다. 이 사이트에서는 어떤 광고 네트워크도 운영되지 않습니다.</p>
    <h2>5. 유럽연합 밖으로의 이전</h2>
    <p>호스팅 업체의 로그는 미국에서 처리될 수 있습니다.{GA4_ID && ' Google Analytics 데이터는 미국의 Google LLC로 이전될 수 있습니다.'}{CLARITY_ID && ' Clarity 데이터는 미국의 Microsoft Corporation으로 이전될 수 있습니다.'} 이러한 이전은 EU–미국 데이터 프라이버시 프레임워크(EU–U.S. Data Privacy Framework)와 유럽연합 집행위원회의 표준계약조항에 근거합니다.</p>
«SITE»    <h2>6. 이용자의 권리</h2>
    <p>이용자는 GDPR 제15조~제22조에 따른 열람, 정정, 삭제, 처리 제한, 반대 및 이동의 권리를 가집니다. «MAIL»로 연락해 주시면 1개월 이내에 답변합니다. 이용자 계정이 없으므로 대부분의 경우 이용자를 식별할 수 있는 데이터를 보유하고 있지 않으며, 그 경우 그 사실을 알려 드립니다.</p>
    {GA4_ID && (<p>연락하지 않고 방문자 측정을 거부하려면 브라우저 설정에서 쿠키를 차단하거나 삭제하거나, <a href="«OPTOUT»" «EXT»>Google Analytics 차단 브라우저 부가기능</a>을 설치하십시오. 사이트는 동일하게 작동합니다.</p>)}
    {CLARITY_ID && (<p>안정성 측정의 경우: 브라우저 또는 콘텐츠 차단기로 <code>clarity.ms</code> 도메인을 차단하십시오.</p>)}
    <p>감독기관에 민원을 제기하실 수 있습니다: {LEGAL.supervisoryAuthority} (<a href={LEGAL.supervisoryAuthorityUrl} «EXT»>{LEGAL.supervisoryAuthorityUrl}</a>).«AUT»</p>
    <h2>7. 자동화된 결정 없음</h2>
    <p>계산 결과는 이용자의 요청에 따라 이용자가 입력한 내용으로 이용자의 브라우저에서 산출한 추정치입니다. 어떠한 법적 효과도 없으며 GDPR 제22조에 따른 자동화된 결정이 아닙니다. 프로파일링은 하지 않습니다.</p>
    <p><a href={route('cookies', lang)}>쿠키</a> 페이지도 참조하십시오. 최종 수정일: {LAST_UPDATED}.</p>""",
    cookies="""    <h1>쿠키</h1>
    {GA4_ID ? (<>
    <p>이 사이트는 Google Analytics 방문자 측정 쿠키만 저장합니다. 저장되는 쿠키는 이 방문자 측정용 쿠키가 전부입니다. 처리에 관한 자세한 내용은 <a href={route('privacy', lang)}>개인정보처리방침</a>에 있습니다.</p>
    <h2>저장되는 쿠키</h2>
    <table><thead><tr><th>이름</th><th>제공자</th><th>목적</th><th>보존 기간</th></tr></thead><tbody>
    <tr><td><code>_ga</code></td><td>Google Analytics</td><td>무작위 식별자로 방문자 구분</td><td>최대 13개월(390일)</td></tr>
    <tr><td><code>_ga_«ID»</code></td><td>Google Analytics</td><td>현재 방문 상태 유지</td><td>최대 13개월(390일)</td></tr>
    </tbody></table>
    <p>이 보존 기간은 방문할 때마다 연장되지 않습니다. Google의 기본 설정은 2년이며, 이 사이트는 이를 단축합니다. 목적: 방문자 측정(조회한 페이지, 유입 경로, 기기, 대략적인 국가). IP 주소는 익명 처리됩니다. Google Analytics 4는 IP 주소를 기록하거나 보관하지 않습니다. 광고 및 광고 목적의 공유는 없습니다. 광고 저장, 광고 개인 최적화 및 Google 신호는 비활성화되어 있습니다.</p>
    <p>제공자: «GOOGLE», 아일랜드. 데이터는 EU–미국 데이터 프라이버시 프레임워크(EU–U.S. Data Privacy Framework)와 유럽연합 집행위원회의 표준계약조항에 따라 미국의 Google LLC로 이전될 수 있습니다. Google의 보존 기간: 14개월. 법적 근거: «B».</p>
    <h2>쿠키 거부 방법</h2>
    <p>브라우저 설정에서 쿠키를 차단하거나 삭제하거나, <a href="«OPTOUT»" «EXT»>Google Analytics 차단 브라우저 부가기능</a>을 설치하십시오. 사이트와 계산기는 동일하게 작동합니다.</p>
    </>) : (<>
    <p>이 사이트는 <strong>쿠키를 저장하지 않습니다</strong>. 처리에 관한 자세한 내용은 <a href={route('privacy', lang)}>개인정보처리방침</a>에 있습니다.</p>
    </>)}
    {CLARITY_ID && (<><h2>Microsoft Clarity(쿠키 없음)</h2><p>페이지 안정성은 쿠키 없는 모드의 Microsoft Clarity로 측정합니다. Clarity는 쿠키를 저장하지 않고, 페이지 조회마다 일회용 식별자가 부여되며, 페이지 내용과 입력하신 내용은 가려집니다. <code>clarity.ms</code>를 차단하면 측정이 중단됩니다.</p></>)}
    <h2>입력하신 내용</h2>
    <p>계산은 이용자의 브라우저에서 이루어집니다. 입력하신 내용은 어떤 서버로도 전송되지 않으며 페이지를 닫으면 사라집니다.</p>
    <p>문의: «MAIL». 최종 수정일: {LAST_UPDATED}.</p>""",
    terms_h2='개인정보 및 쿠키',
    terms_sec="""    {GA4_ID ? (<p>계산기에 입력하신 내용은 브라우저에만 남습니다. 이 사이트는 Google Analytics 방문자 측정 쿠키(<code>_ga</code>, <code>_ga_«ID»</code>, 최대 13개월)를 저장하며 광고는 없습니다{CLARITY_ID && '. 페이지 안정성은 쿠키 없이 Microsoft Clarity로 측정합니다'}. 자세한 내용, 법적 근거 및 거부 방법: <a href={route('privacy', lang)}>개인정보처리방침</a> 및 <a href={route('cookies', lang)}>쿠키</a> 페이지.</p>) : (<p>계산기에 입력하신 내용은 브라우저에만 남으며 이 사이트는 쿠키를 저장하지 않습니다{CLARITY_ID && '. 페이지 안정성은 쿠키 없이 Microsoft Clarity로 익명 측정합니다'}. <a href={route('privacy', lang)}>개인정보처리방침</a> 및 <a href={route('cookies', lang)}>쿠키</a> 페이지를 참조하십시오.</p>)}""",
    terms="""    <h1>법적 고지</h1>
    <p>{SITE_URL}의 운영자 정보와 이용 조건입니다.</p>
    <h2>운영자</h2>
    <LegalIdentity lang={lang} />
    <p>콘텐츠 책임자: {AUTHOR_NAME}, {SITE_URL}에 게시된 콘텐츠를 책임집니다.</p>
    <h2>호스팅</h2>
    <LegalIdentity mode="hosting" lang={lang} />
    <h2>사이트의 목적 및 자문 아님</h2>
    <p>이 사이트는 정보 제공을 위해 계산기와 안내서를 무료로 제공합니다. 결과는 각 페이지에 인용된 공식 규정과 세율을 바탕으로 한 추정치이며, 개인별 자문, 결정 또는 어떤 기관의 확약도 아닙니다. 방법과 한계: <a href={route('method', lang)}>방법론</a>.</p>
    <h2>책임의 한계</h2>
    <p>매개변수는 갱신되며 계산은 기준 사례로 검증되지만, 오류가 없음을 보장하지는 않습니다. 운영자는 추정치만을 근거로 내린 결정에 대해 책임지지 않습니다. 오류는 <a href={route('contact', lang)}>문의 페이지</a>로 알려 주십시오.</p>
    <h2>지식재산권</h2>
    <p>텍스트, 디자인 및 코드는 운영자에게 귀속됩니다. 원본 페이지 링크를 포함한 짧은 인용은 허용됩니다.</p>
    <h2>«H2»</h2>
«SEC»
    <h2>콘텐츠 신고</h2>
    <p>불법 콘텐츠는 페이지 주소와 사유를 적어 «MAIL»로 신고해 주십시오.</p>
    <h2>준거법</h2>
    <p>프랑스 법이 적용됩니다. 원만한 합의가 이루어지지 않을 경우 {LEGAL.jurisdiction}의 관할 법원이 관할합니다. 최종 수정일: {LAST_UPDATED}.</p>""",
)

# Titre H2 d'une section « données personnelles / cookies » d'une page existante (à joindre à SECTION_DONNEES).
SECTION_ITKO = r'dati personali|privacy e cookie|cookie e dati|protezione dei dati|개인정보|쿠키'

REG.update(REG_NORD); REG.update(REG_ITKO); T.update(T_NORD); T.update(T_ITKO)

# Section « données personnelles » d'une page de mentions existante, toutes langues.
SECTION_DONNEES = re.compile(
    r'(cookie|donn[ée]es personnelles|renseignements personnels|t[ée]moins'
    r'|personal (data|information)|cookies and personal|privacy and cookies|data protection'
    r'|datenschutz|daten und cookies|cookies und daten'
    r'|datos personales|privacidad y cookies|cookies y datos|persoonsgegevens|privacy en cookies|' + SECTION_NORD + '|' + SECTION_ITKO + ')', re.I)


def remplir(txt, lang, region):
    r = REG[lang].get(region, REG[lang][''])
    base = T[lang]['base'].replace('«BASE»', r['base'])
    out = (txt.replace('«B»', base).replace('«LOI»', r['loi']).replace('«AUT»', r['aut'])
              .replace('«ID»', ID).replace('«MAIL»', MAIL).replace('«OPTOUT»', GA_OPTOUT)
              .replace('«EXT»', EXT).replace('«GOOGLE»', GOOGLE_IE).replace('«MS»', MS_IE))
    if lang == 'es' and region != 'ES':
        # La LSSI-CE est la loi espagnole : sur un site es-US, es-MX… elle n'a rien à faire (tramitecalc.com, défaut 22).
        out = out.replace('Información exigida por el artículo 10 de la Ley 34/2002, de servicios de la sociedad de la información y de comercio electrónico (LSSI-CE), para {SITE_URL}.',
                          'Información sobre el titular de {SITE_URL}.')
    if lang == 'fr' and region == 'CA':
        # Français du Canada : « témoin » (OQLF) ; les identifiants de route restent en anglais.
        out = re.sub(r"(?<!['/_])\bcookies\b(?!['/])", 'témoins', out)
        out = re.sub(r"(?<!['/_])\bcookie\b(?!['/])", 'témoin', out)
        out = re.sub(r"(?<!['/_])\bCookies\b(?!['/])", 'Témoins', out)
        out = out.replace('<h1>Témoins</h1>', '<h1>Témoins (cookies)</h1>')
    return out


def imports(depth, body):
    up = '../' * depth
    noms = [n for n in ('AUTHOR_NAME', 'CLARITY_ID', 'CONTACT_EMAIL', 'GA4_ID', 'LAST_UPDATED', 'LEGAL',
                        'SITE_NAMES', 'SITE_URL') if re.search(r'\b' + n + r'\b', body) or n in ('GA4_ID', 'CLARITY_ID', 'SITE_NAMES')]
    lignes = [f"import PageLayout from '{up}layouts/PageLayout.astro';"]
    if 'LegalIdentity' in body:
        lignes.append(f"import LegalIdentity from '{up}components/LegalIdentity.astro';")
    exports = set(re.findall(r'export const (\w+)', lire('src/data/site-config.ts')))
    absents = [n for n in noms if n not in exports and n in ('CLARITY_ID', 'GA4_ID')]
    noms = [n for n in noms if n not in absents]
    lignes.append(f"import {{ {', '.join(noms)} }} from '{up}data/site-config';")
    # Site ancien sans CLARITY_ID (ou GA4_ID) dans site-config : la mesure correspondante n'existe pas.
    lignes += [f"const {n} = '';" for n in absents]
    lignes.append(f"import {{ route }} from '{up}i18n/routes';")
    return '\n'.join(lignes)


def page(lang, kind, region, depth, body):
    t = T[lang]
    titre = remplir(t['title'][kind], lang, region)
    bc = remplir(t['bc'][kind], lang, region)
    if kind == 'terms':
        desc = f"'{t['desc']['terms']}'"
    else:
        desc = f"GA4_ID ? '{t['desc'][kind + '_ga']}' : '{t['desc'][kind + '_no']}'"
    desc = remplir(desc, lang, region)
    return ("---\n" + imports(depth, body) + f"\nconst lang = '{lang}';\n"
            f"const title = `{titre} – ${{SITE_NAMES[lang]}}`;\n"
            f"const description = {desc};\n"
            "---\n"
            "{/* Page générée par scripts/gen-legal-pages.py (trame, décision GA4 du 2026-10-17). Ne pas\n"
            "     retoucher à la main : relancer le script. Un passage propre au site se garde entre\n"
            "     les marqueurs site:debut et site:fin (en tête de page : site-tete:debut et site-tete:fin). Corrigée\n"
            "     à la main : ajouter ici la phrase RELUE de gen-legal-pages.py (plus jamais récrite). */}\n"
            "<PageLayout title={title} description={description} lang={lang} noindex={true} "
            f"breadcrumbs={{[{{ label: '{bc}' }}]}} showAuthor={{false}}>\n"
            '  <div class="prose prose-slate max-w-none">\n' + body + "\n  </div>\n</PageLayout>\n")


def bloc_site(ancien, nom='site'):
    m = re.search(r'[ \t]*\{/\* ' + nom + r':debut \*/\}[\s\S]*?\{/\* ' + nom + r':fin \*/\}\n?', ancien or '')
    return m.group(0) if m else ''


def avec_tete(body, ancien):
    """Passage propre au site en TÊTE de page, sous le H1, entre {/* site-tete:debut */} et {/* site-tete:fin */}
    (2026-11-27, jaesangyesan.com : « rien de ce que vous tapez n'est envoyé » avant le cadre juridique) : gardé
    à la régénération, comme le bloc site:debut / site:fin."""
    tete = bloc_site(ancien, 'site-tete')
    if not tete:
        return body
    tete = tete if tete.endswith('\n') else tete + '\n'
    return re.sub(r'(</h1>\n)', lambda m: m.group(1) + tete, body, count=1) if '</h1>\n' in body else tete + body


def section_terms(lang, region):
    t = T[lang]
    return (f"    <h2>{remplir(t['terms_h2'], lang, region)}</h2>\n"
            + remplir(t['terms_sec'], lang, region))


def patch_terms(src, lang, region):
    """Remplace la section « données personnelles » d'une page de mentions existante.
    Renvoie (nouveau_source, mode) ; mode = 'section' | 'ajout' | 'deja'."""
    sec = section_terms(lang, region)
    if 'gen-legal-pages:terms' in src:
        nouveau = re.sub(r'[ \t]*\{/\* gen-legal-pages:terms \*/\}[\s\S]*?\{/\* /gen-legal-pages:terms \*/\}',
                         lambda _: '    {/* gen-legal-pages:terms */}\n' + sec + '\n    {/* /gen-legal-pages:terms */}', src)
        return nouveau, 'deja'
    marque = '    {/* gen-legal-pages:terms */}\n' + sec + '\n    {/* /gen-legal-pages:terms */}\n'
    for m in re.finditer(r'[ \t]*<h2[^>]*>([\s\S]*?)</h2>', src):
        if SECTION_DONNEES.search(re.sub(r'<[^>]+>', '', m.group(1))):
            fin = re.search(r'\n[ \t]*<h2|\n[ \t]*</div>\s*\n?\s*</PageLayout>', src[m.end():])
            stop = m.end() + fin.start() + 1 if fin else len(src)
            return src[:m.start()] + marque + src[stop:], 'section'
    # Pas de section : avant le dernier <h2> (droit applicable, en général).
    h2s = list(re.finditer(r'\n[ \t]*<h2', src))
    if h2s:
        k = h2s[-1].start() + 1
        return src[:k] + marque + src[k:], 'ajout'
    k = src.rfind('</div>')
    return src[:k] + marque + '  ' + src[k:], 'ajout'


def ajoute_imports(src, depth):
    """Ajoute à la page de mentions les noms qu'utilise la section (GA4_ID, CLARITY_ID, route)."""
    up = '../' * depth
    fm = src.split('---', 2)
    if len(fm) < 3:
        return src
    tete = fm[1]
    m = re.search(r"import\s*\{([^}]*)\}\s*from\s*'[./]*data/site-config(\.ts)?';", tete)
    exports = set(re.findall(r'export const (\w+)', lire('src/data/site-config.ts')))
    besoin = {n for n in ('GA4_ID', 'CLARITY_ID', 'CONTACT_EMAIL') if n in exports}
    absents = [n for n in ('GA4_ID', 'CLARITY_ID') if n not in exports and not re.search(r'const ' + n + r'\b', tete)]
    if m:
        noms = {n.strip() for n in m.group(1).split(',') if n.strip()}
        tete = tete.replace(m.group(0), m.group(0).replace(m.group(1), ' ' + ', '.join(sorted(noms | besoin)) + ' '))
    else:
        tete += f"import {{ {', '.join(sorted(besoin))} }} from '{up}data/site-config';\n"
    if not re.search(r'\broute\b', tete):
        tete += f"import {{ route }} from '{up}i18n/routes';\n"
    tete += ''.join(f"const {n} = '';\n" for n in absents)
    return '---' + tete + '---' + fm[2]


BLOC_GA4 = re.compile(r'(?:[ \t]*\{/\*[^*]*?(?:GA4|régime)[\s\S]*?\*/\}\n)*[ \t]*\{GA4_ID && [\s\S]*?</>\)\}\n(?:[ \t]*\{/\*[^*]*?GA4[\s\S]*?\*/\}\n[ \t]*\{GA4_ID && [\s\S]*?</>\)\}\n)?')


def patch_layout():
    """Remplace le(s) bloc(s) GA4 du BaseLayout du site par ceux de la trame, sans toucher au reste."""
    f = os.path.join(SITE, 'src/layouts/BaseLayout.astro')
    if not os.path.isfile(f) or not os.path.isfile(TRAME_LAYOUT):
        sys.exit(f'gen-legal-pages --layout : {f} ou {TRAME_LAYOUT} introuvable')
    trame = BLOC_GA4.search(open(TRAME_LAYOUT, encoding='utf-8').read())
    src = open(f, encoding='utf-8').read()
    site = BLOC_GA4.search(src)
    if not trame or not site:
        sys.exit('gen-legal-pages --layout : bloc {GA4_ID && …} introuvable ; reporter le bloc GA4 de la trame à la main.')
    if site.group(0) == trame.group(0):
        print('  src/layouts/BaseLayout.astro : bloc GA4 déjà celui de la trame')
        return
    nouveau = src[:site.start()] + trame.group(0) + src[site.end():]
    if 'CONSENT_MODE' not in re.search(r'^---[\s\S]*?---', nouveau).group(0):
        sys.exit('gen-legal-pages --layout : CONSENT_MODE non importé dans le layout ; à reprendre à la main.')
    if DRY:
        print('  (essai) src/layouts/BaseLayout.astro : bloc GA4 remplacé par celui de la trame')
        return
    open(f, 'w', encoding='utf-8').write(nouveau)
    print('  src/layouts/BaseLayout.astro : bloc GA4 remplacé par celui de la trame')


def main():
    if not os.path.isdir(os.path.join(SITE, 'src')):
        sys.exit(__doc__)
    ga4, tags = config()
    # Sans GA4_ID (2026-11-27, défaut 22 : un site neuf restait sans pages légales, ou avec celles d'un autre site) : les
    # pages ABSENTES ou déjà générées par ce script sont écrites ; une page écrite à la main est gardée, sauf --force.
    prudent = not ga4 and not FORCE
    if LAYOUT:
        patch_layout()
    locales, chemins = routes()
    if not locales:
        sys.exit('gen-legal-pages : LOCALES introuvable dans src/i18n/routes.ts')
    defaut_region = next((tags[l].split('-')[1] for l in locales if '-' in tags.get(l, '')), '')
    ecrits, ignores = [], []
    for lang in locales:
        if lang not in T:
            ignores.append(lang)
            continue
        tag = tags.get(lang, lang)
        region = tag.split('-')[1].upper() if '-' in tag else defaut_region
        for kind in ('privacy', 'cookies', 'terms'):
            chemin = chemins.get((kind, lang))
            if not chemin:
                ignores.append(f'{lang}:{kind} (route absente de routes.ts)')
                continue
            f = fichier(chemin)
            depth = os.path.relpath(f, os.path.join(SITE, 'src')).count(os.sep)
            ancien = open(f, encoding='utf-8').read() if os.path.isfile(f) else ''
            if RELUE in ancien:
                ignores.append(f'{os.path.relpath(f, SITE)} (« {RELUE} » : gardée)')
                continue
            if prudent and ancien and 'gen-legal-pages.py (trame' not in ancien:
                ignores.append(f'{os.path.relpath(f, SITE)} (écrite à la main, GA4 absent : gardée ; --force pour la remplacer)')
                continue
            if kind == 'terms' and ancien and 'gen-legal-pages.py (trame' not in ancien:
                src, mode = patch_terms(ancien, lang, region)
                src = ajoute_imports(src, depth)
                ecrits.append((f, src, f'section « données personnelles » ({mode})'))
                continue
            body = remplir(T[lang][kind], lang, region)
            if kind == 'terms':
                body = body.replace('    <h2>«H2»</h2>\n«SEC»',
                                    '    {/* gen-legal-pages:terms */}\n' + section_terms(lang, region) + '\n    {/* /gen-legal-pages:terms */}')
            bloc = bloc_site(ancien)
            body = avec_tete(body.replace('«SITE»', bloc), ancien)
            neuf = page(lang, kind, region, depth, body)
            # Un modèle sans «SITE» (mentions) ne doit pas perdre le passage propre au site ni ses imports
            # (rentindexer.com, 2026-10-24 : bloc licences effacé sur 5 pages).
            if bloc and bloc.strip() not in neuf:
                neuf = neuf.replace('\n  </div>\n</PageLayout>\n', '\n' + bloc.rstrip('\n') + '\n  </div>\n</PageLayout>\n', 1)
            if ancien.startswith('---\n'):
                fm = ancien.split('---\n', 2)[1]
                manquants = [l for l in fm.splitlines() if l.startswith('import ') and l not in neuf]
                if manquants:
                    neuf = neuf.replace('---\n', '---\n' + '\n'.join(manquants) + '\n', 1)
            ecrits.append((f, neuf, 'page entière'))
    for f, src, quoi in ecrits:
        rel = os.path.relpath(f, SITE)
        if DRY:
            print(f'  (essai) {rel} : {quoi}')
            continue
        os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, 'w', encoding='utf-8').write(src)
        print(f'  {rel} : {quoi}')
    print(f'gen-legal-pages : {len(ecrits)} page(s) {"à écrire" if DRY else "écrite(s)"}, GA4 {ga4 or "absent"}'
          + (f' ; non gérées, à rédiger à la main : {", ".join(ignores)}' if ignores else ''))


if __name__ == '__main__':
    main()
