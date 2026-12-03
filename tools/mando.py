#!/usr/bin/env python3
"""Fill the owner's selection sheet (an HTML 'mando' outside this repo) with every
kept candidate, pre-ticking the current data/*.json selection.

    python3 tools/mando.py <path to the mando skeleton made by nuevo-html.sh>

Writes only between the CONTENIDO markers. The export gives
{"problems": [...ids], "lessons": [...ids]} for tools/pick.py --ids.
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pick import CLIPS, hms, load  # noqa: E402  (tools/pick.py)

HERE = Path(__file__).resolve().parent.parent
END = "<!-- CONTENIDO:FIN -->"


def rows(kind: str, chosen: set[str]) -> str:
    out = []
    data = [r for r in load(kind) if r.get("keep")]
    data.sort(key=lambda r: (-r.get("strength", 0), r["speaker"]))
    for r in data:
        title = r["problem"] if kind == "problems" else r["tried"]
        extra = (f"Working on it: {r['working_on_it']}" + (f" ({r['working_on_it_detail']})" if r.get("working_on_it_detail") else "")) \
            if kind == "problems" else f"Mechanism: {r['mechanism']}"
        flags = []
        if r["header_speaker"] != r["speaker"].replace(" (host)", ""):
            flags.append(f"archivo: {r['header_speaker']}")
        if r.get("tone_risk"):
            flags.append("riesgo de tono")
        if "(host)" in r["speaker"]:
            flags.append("presentador")
        if r.get("note"):
            flags.append(r["note"])
        out.append(
            f'<tr><td><input type="checkbox" data-mando="{kind}:{r["id"]}"{" checked" if r["id"] in chosen else ""} aria-label="Elegir {r["id"]}"></td>'
            f'<td class="num" data-valor="{r.get("strength", 0)}">{r.get("strength", 0)}</td>'
            f'<td><strong>{html.escape(title)}</strong><br><em>&laquo;{html.escape(r["quote"])}&raquo;</em><br><small>{html.escape(extra)}</small></td>'
            f'<td>{html.escape(r["speaker"])}<br><small>{r["date"]} · <a href="{html.escape(r["youtube_url"])}&t={CLIPS[r["id"]]}s" target="_blank" rel="noopener">&#9654; {hms(CLIPS[r["id"]])}</a> · {r["topic"]}</small></td>'
            f'<td><small>{html.escape(" · ".join(flags))}</small></td></tr>')
    return "\n".join(out), len(data)


def main(argv: list[str]) -> int:
    target = Path(argv[0])
    chosen = {c["id"] for k in ("problems", "lessons") for c in json.loads((HERE / "data" / f"{k}.json").read_text())}
    pr, np_ = rows("problems", chosen)
    lr, nl = rows("lessons", chosen)
    n_p = len(json.loads((HERE / "data" / "problems.json").read_text()))
    n_l = len(json.loads((HERE / "data" / "lessons.json").read_text()))
    head = '<thead><tr><th>Elegir</th><th data-orden="num">Fuerza</th><th>Tarjeta y cita</th><th data-orden="texto">Quién · cuándo</th><th>Avisos</th></tr></thead>'
    body = f'''
<div class="veredicto">
  <h2>Veredicto</h2>
  <p>Hay <strong>{np_} problemas</strong> y <strong>{nl} lecciones</strong> que los clasificadores dan por válidos. Están marcadas las {n_p} y {n_l} de mi preselección provisional: las de más fuerza, sin repetir invitado y sin el presentador. <span class="soporte sop-inferido">la fuerza la puso un subagente</span></p>
  <p><strong>Lo que te toca:</strong> desmarca las que no quieras y marca las que sí. En las que dejes marcadas, pulsa la hora (&#9654;): el vídeo arranca dos segundos antes de la frase. Si lo que oyes no coincide con la cita, o no habla esa persona, desmárcala. Las marcas se guardan solas aunque cierres la hoja.</p>
  <p>Al terminar, pulsa «Exportar como JSON» y pégamelo en Claude Code. La página se regenera con tu selección y se vuelve a comprobar entera.</p>
  <div class="kpis">
    <div class="kpi"><span class="valor">{np_}</span><span class="etq">Problemas válidos</span></div>
    <div class="kpi"><span class="valor">{nl}</span><span class="etq">Lecciones válidas</span></div>
  </div>
</div>
<section id="problemas"><h2>Build: problemas que dijeron abiertos</h2>
<div class="tabla-envoltorio"><table>{head}<tbody>
{pr}
</tbody></table></div></section>
<section id="lecciones"><h2>Don't build (yet): lecciones de sus propias apuestas</h2>
<div class="tabla-envoltorio"><table>{head}<tbody>
{lr}
</tbody></table></div></section>
'''
    s = target.read_text(encoding="utf-8")
    start = s.index("-->", s.index("<!-- CONTENIDO:INICIO")) + 3
    s = s[:start] + "\n" + body + "\n" + s[s.index(END):]
    target.write_text(s, encoding="utf-8")
    print(f"{target}: {np_} problems, {nl} lessons, {len(chosen)} pre-ticked")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
