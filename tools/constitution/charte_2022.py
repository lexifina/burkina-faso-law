"""Add the Charte de la Transition du 14 octobre 2022 to chartes/2022-charte-de-la-transition/.

    python -X utf8 tools/constitution/charte_2022.py <download dir> [--check OCRDIR] [--commit]

The Charter (signed in Ouagadougou on 14 October 2022, in force on signature under its article 27) is a scanned PDF
in the "textes fondamentaux" of LegiBurkina, the platform of the Secrétariat général du Gouvernement (SOURCE). The
script downloads it into <download dir> (unless already there) and checks its sha256. The scan has no text layer, so
the text is transcribed below; --check OCRDIR compares the transcription with a Tesseract (fra) reading of the scan,
one text file per page (p001.txt ...), after the corrections listed in FIXES, each read on the scan, and prints
"N/N match" per file. It writes the preamble, the 27 articles, the structure (titles and chapters), the closing
formula and the act confirming the designation of the President of the Transition that follows the Charter in the PDF.

--commit makes one commit on top of HEAD with git plumbing (temporary index; the work tree is not used): author the
Charter, committer Lexifina, author date noon (UTC, Ouagadougou) on 14 October 2022, committer date now and never
before HEAD's. A second commit adds this tool. It does not push.

The Charter was revised on 25 May 2024 and replaced by the Charte de la Révolution of 27 March 2026; neither of those
texts is held here, as no official copy of them was found online.
"""
import hashlib
import os
import re
import subprocess
import sys
import time
import urllib.request

SOURCE = "https://legiburkina.gov.bf/documents/9174b537-f54b-4c5d-97d1-d8c66f9d50d3/download"
PAGE = "https://www.legiburkina.gov.bf/textesFondamentaux"
SHA256 = "6d6dfaba77b13304"  # first 16 hex digits; the full digest is printed and recorded in README.md
IN_FORCE = "2022-10-14"
DIR = "chartes/2022-charte-de-la-transition/"

PREAMBULE = """# Préambule

Nous, Forces vives de la Nation ;
Nous fondant sur la Constitution du 02 juin 1991 ;
Nous fondant sur l'Acte fondamental du Mouvement Patriotique pour la Sauvegarde et la Restauration du 05 octobre 2022 ;
Considérant les évènements du 24 janvier 2022 ayant conduit à une période de transition ;
Considérant le caractère patriotique et populaire des évènements des 30 septembre, 1er et 02 octobre 2022 ayant conduit à la démission du Président de la transition et la dissolution des organes de la transition ;
Considérant la nécessité de doter le Burkina Faso d'organes de transition afin de combler le vide institutionnel ;
Considérant l'urgence de trouver dans l'inclusion et la vérité une réponse appropriée à la crise sécuritaire et humanitaire dans un cadre institutionnel avec l'assentiment et la mobilisation du peuple ainsi que l'accompagnement de la communauté internationale ;
Considérant notre attachement aux valeurs d'intégrité, de patriotisme et de justice ;
Considérant la nécessité de promouvoir la démocratie et la bonne gouvernance ;
Adhérant aux valeurs et principes démocratiques contenus dans les instruments juridiques internationaux et régionaux auxquels le Burkina Faso a souscrit ;
Adoptons la présente Charte dont le présent préambule fait partie intégrante.
"""

STRUCTURE = """# Structure (titres et chapitres)

TITRE I : DES VALEURS, PRINCIPES ET MISSIONS DE LA TRANSITION (articles 1 et 2)
CHAPITRE I : DES VALEURS ET PRINCIPES DE LA TRANSITION (article 1)
CHAPITRE II : DES MISSIONS DE LA TRANSITION (article 2)
TITRE II : DES ORGANES DE LA TRANSITION (articles 3 à 18)
CHAPITRE I : DU PRESIDENT DE LA TRANSITION (articles 4 à 6)
CHAPITRE II : DU GOUVERNEMENT DE TRANSITION (articles 7 à 10)
CHAPITRE III : DE L'ASSEMBLEE LEGISLATIVE DE TRANSITION (articles 11 à 18)
TITRE III : DE LA REVISION DE LA CHARTE DE LA TRANSITION (articles 19 et 20)
TITRE IV : DES DISPOSITIONS TRANSITOIRES ET FINALES (articles 21 à 27)
"""

ARTICLES = {
    1: """Outre les valeurs et principes définis par la Constitution du 02 juin 1991, la transition sera conduite suivant les valeurs et principes ci-après :
- le patriotisme, l'intégrité, la dignité ;
- le civisme, la citoyenneté, la solidarité ;
- la vérité, la justice, la réconciliation ;
- le respect des droits humains, l'équité, le genre ;
- la bonne gouvernance, le dialogue, l'inclusion.""",
    2: """Les principales missions de la Transition sont :
- rétablir et renforcer la sécurité sur l'ensemble du territoire national ;
- apporter une réponse urgente, efficace et efficiente à la crise humanitaire ;
- promouvoir la bonne gouvernance et la lutte contre la corruption ;
- engager des réformes politiques, administratives et institutionnelles en vue de renforcer la culture démocratique et consolider l'Etat de droit ;
- œuvrer à la réconciliation nationale et à la cohésion sociale ;
- assurer l'organisation d'élections libres, transparentes, équitables et inclusives.""",
    3: """Les organes de la Transition sont :
- le Président de la transition ;
- le Gouvernement de transition ;
- l'Assemblée législative de transition.""",
    4: """Le Président de la transition exerce les fonctions de Président du Faso, Chef de l'Etat. Il veille au respect de la Constitution et de la Charte de la transition. Ses pouvoirs et prérogatives sont ceux définis dans la présente Charte et au Titre III de la Constitution du 02 juin 1991, à l'exception de ceux incompatibles avec la conduite de la transition.
Le Président de la transition fixe les grandes orientations de la politique de l'Etat, veille au fonctionnement régulier des pouvoirs publics, dispose du pouvoir réglementaire et légifère par voie d'ordonnance.
Le mandat du Président de la transition prend fin avec l'investiture du Président issu de l'élection présidentielle.
Le Président de la transition n'est pas éligible aux élections présidentielle, législatives et municipales, qui seront organisées pour mettre fin à la Transition.""",
    5: """Le Président du Mouvement Patriotique pour la Sauvegarde et la Restauration assure les fonctions de Président de la transition, Chef de l'Etat, Chef suprême des Forces armées nationales.
En cas de vacance de la présidence de la transition, les fonctions du Président de la transition sont exercées par le Premier ministre en attendant la désignation d'un nouveau Président de la transition.""",
    6: """Le Président de la transition est investi par le conseil constitutionnel.
Au cours de la cérémonie d'investiture, le Président de la transition prête le serment suivant : « Je jure devant le Peuple burkinabè et sur mon honneur de préserver, de respecter, de faire respecter et de défendre la Constitution, la Charte de la transition et les lois, de tout mettre en œuvre pour garantir la justice à tous les habitants du Burkina Faso ».""",
    7: """Le Gouvernement de Transition est composé d'un Premier Ministre et de vingt-cinq ministres au maximum.""",
    8: """Le Premier Ministre est nommé par le Président de la transition.
Le Président de la transition met fin à ses fonctions.
Le Premier ministre exerce les prérogatives définies dans la présente Charte et au Titre IV de la Constitution du 02 juin 1991, à l'exception de celles incompatibles avec la conduite de la Transition.
Le Premier ministre de la transition n'est pas éligible aux élections présidentielle, législatives et municipales qui seront organisées pour mettre fin à la Transition.""",
    9: """Le Premier ministre et les autres membres du Gouvernement doivent remplir les conditions suivantes:
- être de nationalité burkinabè ;
- être majeur, jouir de ses droits civiques et politiques et ne pas être dans un cas d'incapacité prévu par la loi;
- n'avoir jamais fait l'objet d'une condamnation pénale pour crime ou délit touchant à l'honneur et à la probité ;
- avoir les compétences requises ;
- être intègre, impartial et de bonne moralité.""",
    10: """Les membres du Gouvernement de transition sont nommés par le Président de la transition sur proposition du Premier ministre.""",
    11: """L'Assemblée législative de transition est l'organe législatif de la Transition.
L'Assemblée législative de transition exerce les prérogatives définies dans la présente Charte et au titre V de la Constitution du 02 juin 1991, à l'exception de celles qui sont incompatibles avec la conduite de la Transition.""",
    12: """L'Assemblée législative de transition est composée de personnalités qualifiées et compétentes, remplissant les conditions suivantes :
- être de nationalité burkinabè ;
- être majeur, jouir de ses droits civiques et politiques et ne pas être dans un cas d'incapacité prévu par la loi ;
- n'avoir jamais fait l'objet d'une condamnation pénale pour crime ou délit touchant à l'honneur et à la probité ;
- être intègre, impartial et de bonne moralité.""",
    13: """La fonction de membre de l'Assemblée législative de transition est gratuite.
Toutefois, les membres de l'Assemblée législative de transition perçoivent une indemnité de session.""",
    14: """L'Assemblée législative de transition est composée de soixante-onze membres répartis comme suit :
- vingt (20) personnalités désignées par le Chef de l'État dont une Personne déplacée interne et un Burkinabè de l'extérieur ;
- treize (13) personnalités non affiliées à un parti ou mouvement politique désignées par les forces vives des régions, soit une personnalité par région ;
- douze (12) personnalités représentant les partis et mouvements politiques dont quatre (04) pour l'ex-Alliance des Partis Politiques de la Majorité, quatre (04) membres de l'ex-Chef de File de l'Opposition Politique, deux (02) de l'ex-Opposition Non Affiliées et deux (02) des autres partis ;
- seize (16) personnalités représentant les Forces de Défense et de Sécurité (FDS) avec une prise en compte de toutes les forces combattantes ;
- dix (10) personnalités représentant les Organisations de la Société Civile dont deux (02) du secteur privé, deux (02) du secteur agricole, deux (02) de la jeunesse, deux (02) femmes et deux (02) personnes vivant avec un handicap.""",
    15: """L'Assemblée législative de transition adopte son Règlement et procède à la mise en place de ses organes.""",
    16: """Le Président de l'Assemblée législative de transition est élu par ses pairs à la session inaugurale.
La fonction de membre du Bureau de l'Assemblée législative de transition est incompatible avec l'exercice de toute autre fonction juridictionnelle et de tout autre mandat, au cours de la Transition, à l'exception de ceux liés à son statut de membre de l'Assemblée législative de transition.
Le Président de l'Assemblée législative de transition n'est pas éligible aux élections présidentielle, législatives et municipales, qui seront organisées pour mettre fin à la Transition.""",
    17: """Les fonctions de membre de l'Assemblée législative de transition sont incompatibles avec celles de Président de la transition et de membres du Gouvernement, l'exercice de toute autre fonction juridictionnelle et de tout autre mandat électif, à l'exception de ceux liés au statut de membre de l'Assemblée législative de transition.""",
    18: """L'Assemblée législative de transition est en session permanente dès sa mise en place.""",
    19: """L'initiative de la révision de la présente Charte appartient concurremment au Président de la transition et au tiers des membres de l'Assemblée législative de transition.""",
    20: """La révision de la présente Charte intervient après un vote à la majorité des deux tiers des membres composant l'Assemblée législative de transition.
Le Président de la transition procède à la promulgation de l'acte de révision.""",
    21: """La durée de la Transition est fixée à vingt et un (21) mois à compter du 02 octobre 2022.""",
    22: """En attendant la mise en place de l'Assemblée législative de transition, le Président de la transition légifère par ordonnance.""",
    23: """Les institutions de la période de la Transition fonctionnent jusqu'à l'installation effective des nouvelles institutions issues des élections.""",
    24: """En cas de contrariété entre la Charte de la Transition et la Constitution du 02 juin 1991, les dispositions de la présente Charte s'appliquent.""",
    25: """Jusqu'à l'investiture du Président de la transition, le Président du Mouvement Patriotique pour la Sauvegarde et la Restauration prend les mesures nécessaires au fonctionnement des pouvoirs publics, à la vie de la Nation, à la protection des citoyens et à la sauvegarde des droits et libertés.""",
    26: """Dès son entrée en vigueur, la présente Charte abroge l'Acte fondamental du 05 octobre 2022.""",
    27: """La présente Charte entre en vigueur dès sa signature et sera publiée au Journal Officiel du Faso.""",
}

SIGNATURES = """# Signatures

Ouagadougou, le 14 octobre 2022.
Chef de l'Etat
"""

CONFIRMATION = """# Acte de confirmation de la désignation du Président de la Transition

Nous, Forces Vives de la Nation,
Confirmons que le Président du Mouvement Patriotique pour la Sauvegarde et la Restauration, désigné à l'article 5 de la Charte de la Transition du 14 octobre 2022, Président de la Transition, est le Capitaine Ibrahim TRAORE, né le 14 mars 1988 à Kera, province du Mouhoun — Burkina Faso.
Ouagadougou, le 14 octobre 2022.
Chef de l'Etat
"""

# OCR misreadings corrected after reading the scan (applied to the Tesseract text before comparison).
FIXES = [
    ("1“ et", "1er et"), ("Je civisme", "le civisme"), ("national \"", "national ;"), ("rétablir et", "- rétablir et"),
    ("TRAN SITION", "TRANSITION"), (". TI\n", ". Il\n"), ("Article S :", "Article 5 :"), ("TITRE IT :", "TITRE III :"),
    ("CHAPITRE II : DE L'ASSEMBLEE", "CHAPITRE III : DE L'ASSEMBLEE"), ("publics , dispose", "publics, dispose"),
    ("transition. -\n", "transition.\n"), ("-  N'avoir", "- n'avoir"), ("-  œuvrer", "- œuvrer"), ("ex-\nOpposition", "ex-Opposition"),
]


def files():
    out = {DIR + "preambule.md": PREAMBULE, DIR + "structure.md": STRUCTURE, DIR + "signatures.md": SIGNATURES,
           DIR + "acte-de-confirmation.md": CONFIRMATION}
    for n, text in ARTICLES.items():
        out[DIR + "art-%03d.md" % n] = "# Article %d\n\n%s\n" % (n, text)
    return out


def norm(s):
    s = s.replace("’", "'").replace("“", '"').replace("«", '"').replace("»", '"')
    s = re.sub(r"[;:]", ";", s)  # the scan's list punctuation ( ; / : ) is not read reliably; checked by eye
    return re.sub(r"\s+", " ", s).strip()


def check(ocrdir):
    raw = "\n".join(open(os.path.join(ocrdir, f), encoding="utf-8").read()
                    for f in sorted(os.listdir(ocrdir)) if f.endswith(".txt"))
    raw = raw.replace("’", "'")
    for a, b in FIXES:
        raw = raw.replace(a, b)
    raw = re.sub(r"Page \d+ sur \d+", " ", raw)
    flat = norm(raw)
    ok = 0
    fs = files()
    for path, text in fs.items():
        body = text.split("\n", 2)[2] if text.startswith("# ") else text
        lines = [norm(re.sub(r"^- ", "- ", l)) for l in body.split("\n") if l.strip()]
        lines = [re.sub(r"^- ", "", l) for l in lines]
        if path.endswith("structure.md"):
            lines = [re.sub(r" \(articles? [^)]*\)$", "", l) for l in lines]
        miss = [l for l in lines if l not in flat]
        if miss:
            print("MISMATCH", path, miss[0][:100])
        else:
            ok += 1
    print("%d/%d match" % (ok, len(fs)))


def git(*args, inp=None, env=None):
    r = subprocess.run(["git", *args], input=inp, capture_output=True, env=env, check=True)
    return r.stdout.decode("utf-8").strip()


def main():
    src = os.path.join(sys.argv[1], "charte-transition-2022.pdf")
    if not os.path.exists(src):
        urllib.request.urlretrieve(SOURCE, src)
    sha = hashlib.sha256(open(src, "rb").read()).hexdigest()
    print("sha256", sha, "ok" if sha.startswith(SHA256) else "DIFFERS")
    if not sha.startswith(SHA256):
        sys.exit(1)
    if "--check" in sys.argv:
        check(sys.argv[sys.argv.index("--check") + 1])
    fs = files()
    fs[DIR + "README.md"] = README.format(src=SOURCE, page=PAGE, sha=sha)
    if "--commit" not in sys.argv:
        return
    head = git("rev-parse", "HEAD")
    floor = int(git("log", "-1", "--format=%ct", head))
    index = os.path.join(git("rev-parse", "--git-dir"), "charte.index")
    env = dict(os.environ, GIT_INDEX_FILE=index)

    def commit(paths, msg, author, email, adate, n):
        git("read-tree", head, env=env)
        for p, data in paths.items():
            blob = git("hash-object", "-w", "--stdin", inp=data)
            git("update-index", "--add", "--cacheinfo", "100644,%s,%s" % (blob, p), env=env)
        stamp = max(int(time.time()), floor) + n
        cenv = dict(os.environ, GIT_AUTHOR_NAME=author, GIT_AUTHOR_EMAIL=email,
                    GIT_AUTHOR_DATE=adate or "%d +0000" % stamp, GIT_COMMITTER_NAME="Lexifina",
                    GIT_COMMITTER_EMAIL="burkina-faso-law@lexifina.com", GIT_COMMITTER_DATE="%d +0000" % stamp)
        return git("commit-tree", git("write-tree", env=env), "-p", head, "-m", msg, env=cenv)

    head = commit({p: t.encode("utf-8") for p, t in fs.items()},
                  MESSAGE.format(src=SOURCE, page=PAGE, sha=sha, date=IN_FORCE),
                  "Charte de la Transition du 14 octobre 2022", "charte-de-la-transition-2022@bf.invalid",
                  IN_FORCE + " 12:00:00 +0000", 0)
    print("charter", head)
    tool = open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n")
    head = commit({"tools/constitution/charte_2022.py": tool},
                  "Chartes: the tool that adds the Charte de la Transition du 14 octobre 2022\n\n"
                  "tools/constitution/charte_2022.py downloads the Charter, checks its sha256, writes its text\n"
                  "and makes the commit before this one.\n\nKind: documentation\n",
                  "Lexifina", "burkina-faso-law@lexifina.com", None, 1)
    os.remove(index)
    git("update-ref", "refs/heads/main", head)
    print("main", head)


README = """# Charte de la Transition du 14 octobre 2022

- Source : LegiBurkina, textes fondamentaux (<{page}>), <{src}>
- sha256 du PDF : `{sha}`
- Date : 2022-10-14, signature ; entrée en vigueur dès la signature (article 27)
- Couche texte : PDF scanné ; texte transcrit et contrôlé sur le scan
- Unités : préambule, 27 articles, structure, formule finale, acte de confirmation de la désignation du Président de la Transition
- Version : texte d'origine. La Charte a été révisée le 25 mai 2024 puis remplacée par la Charte de la Révolution du 27 mars 2026 ; ces textes ne sont pas repris ici, faute de copie officielle en ligne.
"""

MESSAGE = """Charte de la Transition du 14 octobre 2022

Text of the Charter as signed, from the scanned PDF in the LegiBurkina textes fondamentaux
({page}), sha256 {sha}: preamble, 27 articles, structure, closing formula and the act confirming
the designation of the President of the Transition. Under article 24 the Charter prevails over the
Constitution where they conflict.

In-force: {date}
In-force-basis: article 27, in force on signature
Source: {src}
Text-layer: scanned; transcribed and checked against the scan
Version: original text, as signed
Kind: constitution
"""

if __name__ == "__main__":
    main()
