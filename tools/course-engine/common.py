"""build.py と make_lex.py が共有する、コースの読み込みと句読点の扱い。"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
DEFAULTS = json.load(open(os.path.join(HERE, "defaults.json"), encoding="utf-8"))


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def course_dir(name):
    """--course は tools/ の下の名前か、原稿のフォルダへのパス（検査用の架空コースなど）。"""
    if os.sep in name or "/" in name:
        return os.path.abspath(name)
    return os.path.join(ROOT, "tools", name)


def load_cfg(course):
    return json.load(open(os.path.join(course, "course.json"), encoding="utf-8"))


def punct(cfg):
    """現地の句読点 → ローマ字側の句読点。既定に course.json の punct を重ねる。"""
    table = dict(DEFAULTS["punct"])
    table.update(cfg.get("punct", {}))
    return table


def words(text, table):
    """句読点を除いて空白で分けた語の列（make_lex と検査で同じ規則）。"""
    return re.sub("[" + re.escape("".join(table)) + "]", "", text).split()
