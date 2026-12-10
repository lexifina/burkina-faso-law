"""Append Loi constitutionnelle n°004-2026/ALT du 20 janvier 2026 to constitution/.

    python -X utf8 tools/constitution/append.py <download dir> [--commit]

The law, as promulgated by Décret n°2026-0090/PF du 13 février 2026, is a scanned PDF on the site of the
Assemblée législative (SOURCE below). The script downloads it into <download dir> (unless already there) and checks
its sha256; as the scan has no text layer, the new wording ("Lire") of each article and title it revises is
transcribed below. It writes art-101, 143, 144, 160-3, 160-4, 160-5 and 160-6 and the three changed title lines of
structure.md, and prints which files differ from HEAD.

--commit makes one commit on top of HEAD with git plumbing (temporary index; the work tree is not used): author the
law, committer Lexifina, author date noon (UTC, Ouagadougou) on the promulgation day, committer date now and never
before HEAD's. A second commit adds this tool. It does not push.
"""
import hashlib
import os
import subprocess
import sys
import time
import urllib.request

SOURCE = "https://www.an.bf/storage/Loi/5uW1vn42LfxVuZByEDTCa5lUX86voa8QNNiBipNu.pdf"
PAGE = "https://www.an.bf/loip/410"
SHA256 = "f59692d3b5d10d9322f226a08ffd213e4780e3f4832a324adc2e60647ca60a87"
IN_FORCE = "2026-02-13"

ART_101 = """# Article 101
La loi fixe les règles concernant :
- la citoyenneté, les droits civiques et l'exercice des libertés publiques ;
- les sujétions liées aux nécessités de la Défense nationale ;
- la nationalité, l'état et la capacité des personnes, les régimes matrimoniaux ;
- les successions et les libéralités ;
- la procédure selon laquelle les coutumes sont constatées et mises en harmonie avec les principes fondamentaux de la Constitution ;
- la promotion du genre ;
- la détermination des crimes et délits ainsi que les peines qui leur sont applicables, la procédure pénale, l'amnistie ;
- l'organisation des tribunaux judiciaires et administratifs et la procédure devant ces juridictions, le statut des magistrats, des officiers ministériels et auxiliaires de justice ;
- l'assiette, le taux et les modalités de recouvrement des impositions de toutes natures ;
- le régime d'émission de la monnaie ;
- les crédits et engagements financiers de l'Etat ;
- le régime électoral de l'Assemblée nationale et des assemblées locales ;
- les nationalisations d'entreprises et les transferts de propriété d'entreprises du secteur public au secteur privé ;
- la création de catégories d'établissements publics ;
- l'état de siège et l'état d'urgence ;
- les circonscriptions électorales ;
- le nombre de sièges et leur répartition ;
- le mode de scrutin ;
- les conditions d'élection et de remplacement par de nouvelles élections en cas de vacance de siège, ainsi que le régime des inéligibilités et des incompatibilités ;
- le statut des députés et le montant de leurs indemnités.
La loi détermine les principes fondamentaux :
- de la protection et de la promotion de l'Environnement et du développement durable ;
- de l'élaboration, de l'exécution et du suivi des plans et programmes nationaux de développement ;
- de la protection et de l'exercice de la liberté de presse ;
- de l'organisation générale de l'Administration ;
- du statut général de la Fonction publique ;
- de l'organisation de la Défense nationale ;
- de l'Enseignement et de la Recherche scientifique ;
- de l'intégration des valeurs culturelles nationales ;
- du régime de la propriété, des droits réels et des obligations civiles et commerciales ;
- du droit du travail, du droit syndical et des institutions sociales ;
- de l'aliénation et de la gestion du domaine de l'Etat ;
- du régime pénitentiaire ;
- de la mutualité et de l'épargne ;
- de l'organisation de la production ;
- du régime des transports et des communications ;
- de l'organisation administrative du territoire ;
- de la libre administration des collectivités territoriales, de leurs compétences et de leurs ressources.
"""

FILES = {
    "constitution/art-101.md": ART_101,
    "constitution/art-143.md": "# Article 143\nLe Burkina Faso est organisé en circonscriptions administratives et en "
    "collectivités territoriales.\n",
    "constitution/art-144.md": "# Article 144\nLes circonscriptions administratives sont créées et supprimées par "
    "décret.\nLes collectivités territoriales sont créées et supprimées par la loi.\n",
    "constitution/art-160-3.md": "# Article 160.3\nIl est institué un organe de régulation de la communication et de "
    "la protection des données à caractère personnel.\n",
    "constitution/art-160-4.md": "# Article 160.4\nUne loi organique fixe les attributions, la composition, "
    "l'organisation et le fonctionnement de l'organe institué à l'article 160.3 ci-dessus et en précise la "
    "dénomination.\n",
    "constitution/art-160-5.md": "# Article 160.5\nIl est institué un organe de contrôle et de lutte contre la "
    "corruption.\nL'organe de contrôle et de lutte contre la corruption est l'organe suprême de contrôle "
    "administratif et de lutte contre la corruption.\n",
    "constitution/art-160-6.md": "# Article 160.6\nUne loi organique fixe les attributions, la composition, "
    "l'organisation et le fonctionnement de l'organe institué à l'article 160.5 ci-dessus et en précise la "
    "dénomination.\n",
}

TITLES = {
    "TITRE XI |": "TITRE XI | DE L'ORGANISATION DU TERRITOIRE | Article 143",
    "TITRE XIV ter |": "TITRE XIV ter | DE L'ORGANE DE REGULATION DE LA COMMUNICATION ET DE LA PROTECTION DES "
    "DONNEES A CARACTERE PERSONNEL | Article 160.3",
    "TITRE XIV quater |": "TITRE XIV quater | DE L'ORGANE DE CONTROLE ET DE LUTTE CONTRE LA CORRUPTION | "
    "Article 160.5",
}

MESSAGE = """Constitution: Loi constitutionnelle n°004-2026/ALT du 20 janvier 2026 (arts 101, 143, 144, 160.3-160.6)

Loi constitutionnelle n°004-2026/ALT du 20 janvier 2026 portant révision de la Constitution, declared
in conformity with the Constitution by Décision n°2026-05/CC du 10 février 2026 and promulgated by
Décret n°2026-0090/PF du 13 février 2026. It rewrites art. 101 (domain of the law: "sont constatées",
"les crédits et engagements financiers de l'Etat", new item "de l'organisation administrative du
territoire"), arts 143 and 144 (circonscriptions administratives beside the collectivités territoriales),
arts 160.3-160.6 (an organ for regulating communication and protecting personal data replaces the
Conseil supérieur de la communication; an organ of control and the fight against corruption replaces
the ASCE-LC, the organic laws naming them) and the titles of Titres XI, XIV ter and XIV quater
(structure.md).

Official text from the Assemblée législative (scanned law with its promulgation decree, {page}),
sha256 {sha}; the new wording ("Lire") transcribed. Apostrophes follow the consolidation already on main.
tools/constitution/append.py recreates this commit.

In-force: {date}
In-force-basis: promulgation by Décret n°2026-0090/PF du 13 février 2026; Journal officiel date not given
Act: Constitution
Laws: Loi constitutionnelle n°004-2026/ALT du 20 janvier 2026 (Décret n°2026-0090/PF du 13 février 2026)
Kind: constitution
Source: {src}
"""


def git(*args, inp=None, env=None):
    r = subprocess.run(["git", *args], input=inp, capture_output=True, env=env, check=True)
    return r.stdout.decode("utf-8").strip()


def main():
    src = os.path.join(sys.argv[1], "loi-004-2026.pdf")
    if not os.path.exists(src):
        urllib.request.urlretrieve(SOURCE, src)
    sha = hashlib.sha256(open(src, "rb").read()).hexdigest()
    print("sha256", sha, "ok" if sha == SHA256 else "DIFFERS")
    if sha != SHA256:
        sys.exit(1)
    head = git("rev-parse", "HEAD")
    files = dict(FILES)
    lines = git("show", head + ":constitution/structure.md").split("\n")
    for i, line in enumerate(lines):
        for key, new in TITLES.items():
            if line.startswith(key):
                lines[i] = new
    files["constitution/structure.md"] = "\n".join(lines) + "\n"
    changed = [p for p, t in files.items() if git("show", "%s:%s" % (head, p)) + "\n" != t]
    print("differ from HEAD:", changed)
    if "--commit" not in sys.argv:
        return
    floor = int(git("log", "-1", "--format=%ct", head))
    index = os.path.join(git("rev-parse", "--git-dir"), "constitution.index")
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

    head = commit({p: files[p].encode("utf-8") for p in changed},
                  MESSAGE.format(page=PAGE, sha=sha, date=IN_FORCE, src=SOURCE),
                  "Loi constitutionnelle n°004-2026/ALT du 20 janvier 2026",
                  "loi-constitutionnelle-004-2026-alt@bf.invalid", IN_FORCE + " 12:00:00 +0000", 0)
    print("law", head)
    tool = open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n")
    head = commit({"tools/constitution/append.py": tool},
                  "Constitution: the tool that adds Loi constitutionnelle n°004-2026/ALT\n\n"
                  "tools/constitution/append.py downloads the law, checks its sha256, writes the revised articles\n"
                  "and titles and makes the commit before this one.\n\nKind: documentation\n",
                  "Lexifina", "burkina-faso-law@lexifina.com", None, 1)
    os.remove(index)
    git("update-ref", "refs/heads/main", head)
    print("main", head)


if __name__ == "__main__":
    main()
