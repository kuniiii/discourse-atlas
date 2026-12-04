"""Plain test copies of every artboard for the DOM checks (design/round-2/check/).

The support.js line and the dc script are stripped; the helmet's <style> goes into <head>; the Google Fonts link is
dropped (the families used are installed on the box, so the browser uses the same faces without a network fetch);
image paths point back at canvas/project/img/. Phone boards (390 wide) are wrapped in a 390 px column so they can be
checked inside a laptop-width viewport (the browser guard blocks phone widths).
"""
import json, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent
PROJ = HERE / "canvas" / "project"
OUT = HERE / "check"
OUT.mkdir(exist_ok=True)


def main():
    canvas = json.load(open(PROJ / "canvas.json"))
    names = []
    for f in canvas["order"]:
        src = (PROJ / f).read_text()
        title = re.search(r"<title>(.*?)</title>", src).group(1)
        assert src.count('<script src="./support.js"></script>') == 1, f
        inner = re.search(r"<x-dc>(.*)</x-dc>", src, re.S).group(1)
        helmet = re.search(r"<helmet>(.*?)</helmet>", inner, re.S).group(1)
        style = re.search(r"<style>(.*?)</style>", helmet, re.S).group(1)
        body = re.sub(r"<helmet>.*?</helmet>", "", inner, flags=re.S)
        assert "<script" not in body, f
        body = body.replace('src="img/', 'src="../canvas/project/img/')
        w = canvas["boards"][f]["w"]
        if w == 390:
            body = f'<div style="width:390px">{body}</div>'
        doc = (f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>{title}</title>\n'
               f'<style>{style}</style>\n</head>\n<body>\n{body}\n</body>\n</html>\n')
        name = f.replace(".dc.html", ".html")
        (OUT / name).write_text(doc)
        names.append(dict(file=name, board=f, w=w))
    json.dump(names, open(OUT / "boards.json", "w"), indent=1)
    print(len(names), "check copies")


if __name__ == "__main__":
    main()
