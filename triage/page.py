from html import escape


STYLE = """
*{box-sizing:border-box}
body{margin:auto;padding:clamp(16px,3vw,48px);max-width:1500px;background:#f4f7f8;
color:#183142;font:16px/1.55 system-ui,sans-serif}
header,article,table{background:white;border:1px solid #d9e2e6;border-radius:12px}
header,article{padding:clamp(16px,3vw,32px)}
header{border-top:5px solid #007568}
nav{display:flex;gap:1.3rem;flex-wrap:wrap;margin:1rem 0}
a,h3{color:#00695e}
h1,h3,p{margin:0}
h2{margin:2rem 0 .75rem}
strong{display:block;font-size:1.18rem;margin:.5rem 0}
small,header p{color:#435d6c}
table{width:100%;border-spacing:0;text-align:left;overflow:hidden;font-size:.9rem}
th,td{padding:.7rem;border-bottom:1px solid #e1e9ec;vertical-align:top;word-break:normal;overflow-wrap:normal}
th{background:#203e50;color:white}
tr:last-child td{border:0}
td:first-child,td:nth-child(2){font-weight:600}
.queue-scroll{overflow-x:auto}
#queue th,#queue td{white-space:nowrap}
#queue td[data-label="Subject"]{white-space:normal;min-width:13rem}
#queue td[data-label="Reason"]{white-space:normal;min-width:16rem}
.badge{display:inline-block;border-radius:999px;padding:.12rem .6rem;font-size:.8rem;font-weight:650}
.urgent .badge{color:#a1252b;background:#ffe3e3}
.today .badge{color:#844500;background:#ffedbb}
.normal .badge{color:#12613e;background:#dcf6e7}
#reasons{max-width:850px}
#reasons td:first-child{width:5rem;text-align:center}
#reasons td+td{font-weight:400}
article{margin-bottom:1rem;max-width:850px}
article p{margin-top:.5rem}
"""


def render_page(summary, note, reasons, headers, queue, replies):
    parts = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f'<title>Support inbox</title><style>{STYLE}</style></head><body>',
        f'<header><small>Sample run on {len(queue)} invented emails. Nothing is sent automatically.</small>',
        f'<h1>Support inbox</h1><strong>{escape(summary)}</strong><p>{escape(note)}</p></header>',
        '<nav><a href="#agents">Agent queue</a><a href="#drafts">Drafts awaiting approval</a></nav>',
        '<main><h2 id="routing">Routing reasons</h2><table id="reasons" aria-labelledby="routing">',
        '<thead><tr><th>Emails</th><th>Reason</th></tr></thead><tbody>',
    ]
    for reason, count in reasons:
        parts.append(f'<tr><td>{count}</td><td>{escape(reason)}</td></tr>')
    parts.extend([
        '</tbody></table><h2 id="agents">Agent queue</h2>',
        '<div class="queue-scroll" tabindex="0" role="region" aria-labelledby="agents">',
        '<table id="queue" aria-labelledby="agents"><thead><tr>',
        ''.join(f'<th scope="col">{escape(h)}</th>' for h in headers),
        '</tr></thead><tbody>',
    ])
    for row in queue:
        parts.append(f'<tr class="{escape(row[1])}">')
        for label, value in zip(headers, row):
            content = escape(value)
            if label == "Priority":
                content = f'<span class="badge">{content}</span>'
            parts.append(f'<td data-label="{escape(label)}">{content}</td>')
        parts.append('</tr>')
    parts.append('</tbody></table></div><h2 id="drafts">Drafts awaiting approval</h2>')
    for label, reply in replies:
        parts.append(f'<article><h3>{escape(label)}</h3><p>{escape(reply)}</p></article>')
    parts.append('</main></body></html>')
    return '\n'.join(parts) + '\n'
