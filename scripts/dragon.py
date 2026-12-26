"""Vẽ rồng bay qua biểu đồ contribution -> assets/dragon-{light,dark}.svg
Chạy trên GitHub Actions (cần GITHUB_TOKEN, GH_LOGIN). Chỉ dùng thư viện chuẩn.
Xem thử với dữ liệu giả:  python scripts/dragon.py --demo thu_muc_xuat
"""
import json, math, os, random, sys, urllib.request
from bisect import bisect_left

# ---- Chỉnh ở đây ----
DURATION = 16                 # số giây một vòng bay (nhỏ hơn = nhanh hơn)
BODY, BACK, BELLY = "#d9342b", "#8f1717", "#ffcf5c"   # thân, viền, bụng
GOLD, FIRE = "#f5b02e", "#ff7a1a"                       # sừng, bờm
THEMES = {
    "light": dict(cells=["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"], text="#59636e"),
    "dark":  dict(cells=["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"], text="#9198a1"),
}
# ---------------------

PITCH, CELL, X0, Y0, H = 15, 12, 28, 62, 232
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
SEGS, GAP = 56, 6.2


def fetch(login, token):
    q = """query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{
        totalContributions weeks{contributionDays{weekday contributionLevel}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": q, "variables": {"l": login}}).encode(),
        {"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "dragon"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        sys.exit(f"GitHub API: {data['errors']}")
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    grid = [(c, d["weekday"], LEVELS.index(d["contributionLevel"]))
            for c, w in enumerate(cal["weeks"]) for d in w["contributionDays"]]
    return grid, cal["totalContributions"]


def demo():
    r = random.Random(7)
    g = [(c, d, r.choices(range(5), [50, 20, 14, 10, 6])[0]) for c in range(53) for d in range(7)]
    return g, sum(l * 2 for *_, l in g)


def build(grid, total, theme):
    cols = max(c for c, *_ in grid) + 1
    W = X0 * 2 + cols * PITCH - 3
    mid, amp, wave = Y0 + 51, 36, 235
    f = lambda x: mid + amp * math.sin(2 * math.pi * x / wave)

    # đường bay hình sin, tính theo độ dài cung
    xa, xb, step = -100, W + 420, 2
    xs = [xa + i * step for i in range(int((xb - xa) / step) + 1)]
    arc = [0.0]
    for a, b in zip(xs, xs[1:]):
        arc.append(arc[-1] + math.hypot(b - a, f(b) - f(a)))
    speed = arc[-1] / DURATION
    path = "M" + "L".join(f"{x} {f(x):.1f}" for x in xs[::4])
    MOUTH = 38
    # thời điểm miệng rồng tới hoành độ x
    when = lambda x: (arc[min(bisect_left(xs, x), len(xs) - 1)] - MOUTH) / speed

    def fly(body, back):
        b = back / speed
        b = b - DURATION if b > 0 else b
        return (f'<g>{body}<animateMotion dur="{DURATION}s" begin="{b:.3f}s" repeatCount="indefinite" '
                f'rotate="auto"><mpath href="#p"/></animateMotion></g>')

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
         f'aria-label="Dragon flying over {total} contributions">',
         f'<defs><path id="p" d="{path}"/>'
         f'<linearGradient id="b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BACK}"/>'
         f'<stop offset=".3" stop-color="{BODY}"/><stop offset=".66" stop-color="{BODY}"/>'
         f'<stop offset=".7" stop-color="{BELLY}"/><stop offset="1" stop-color="{GOLD}"/></linearGradient>'
         f'<linearGradient id="m" x1="1" y1="0" x2="0" y2="0"><stop offset="0" stop-color="{FIRE}"/>'
         f'<stop offset="1" stop-color="{BELLY}"/></linearGradient>'
         f'<radialGradient id="g"><stop offset="0" stop-color="#fff"/><stop offset=".3" stop-color="#ffe9a3"/>'
         f'<stop offset=".45" stop-color="{GOLD}" stop-opacity=".55"/><stop offset="1" stop-color="{FIRE}" stop-opacity="0"/>'
         f'</radialGradient></defs>']

    # ô trống + ô có contribution (bị hút vào miệng rồng rồi mọc lại)
    live = []
    for c, d, l in grid:
        x, y = X0 + c * PITCH, Y0 + d * PITCH
        o.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{theme["cells"][0]}"/>')
        if not l:
            continue
        cx, cy = x + CELL / 2, y + CELL / 2
        t1, t2 = when(cx - 34) / DURATION, when(cx + 6) / DURATION
        back = 0.86 + 0.1 * c / cols
        k = f'0;{t1:.4f};{t2:.4f};{back:.4f};{back + .03:.4f};1'
        com = f'dur="{DURATION}s" repeatCount="indefinite" keyTimes="{k}"'
        dx, dy = 6, f(cx + 6) - cy
        live.append(
            f'<g transform="translate({cx} {cy})"><g><animateTransform attributeName="transform" type="translate" {com} '
            f'values="0 0;0 0;{dx} {dy:.1f};0 0;0 0;0 0"/>'
            f'<rect x="-6" y="-6" width="{CELL}" height="{CELL}" rx="2.5" fill="{theme["cells"][l]}">'
            f'<animateTransform attributeName="transform" type="scale" {com} values="1;1;0;0;1;1"/></rect></g></g>')
    o += live

    # thanh tiến trình
    t1, t2 = when(X0) / DURATION, when(W - X0) / DURATION
    bw = W - 2 * X0
    o.append(f'<rect x="{X0}" y="190" width="{bw}" height="6" rx="3" fill="{theme["cells"][0]}"/>'
             f'<rect x="{X0}" y="190" width="0" height="6" rx="3" fill="url(#m)"><animate attributeName="width" '
             f'dur="{DURATION}s" repeatCount="indefinite" keyTimes="0;{t1:.4f};{t2:.4f};.88;.95;1" '
             f'values="0;0;{bw};{bw};0;0"/></rect>'
             f'<text x="{X0}" y="216" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="12" '
             f'fill="{theme["text"]}">{total:,} contributions in the last year</text>')

    # thân rồng: vẽ từ đuôi lên đầu
    leg = lambda s: (f'<g><path d="M-3 4C-9 12-7 17 1 19" fill="none" stroke="{BACK}" stroke-width="7" stroke-linecap="round"/>'
           f'<path d="M-3 4C-9 12-7 17 1 19" fill="none" stroke="{BODY}" stroke-width="5" stroke-linecap="round"/>'
           f'<path d="M0 18l8-3M1 19l9 2M0 20l5 6M-1 20l-4 5" stroke="{GOLD}" stroke-width="2.2" stroke-linecap="round"/>'
           f'<path d="M-6 10q-9 0-13-6q1 9 11 12z" fill="url(#m)"/>'
           f'<animateTransform attributeName="transform" type="rotate" values="{s};{-s};{s}" dur="1.3s" repeatCount="indefinite"/></g>')
    tail = (f'<path d="M4 0C-6-12-18-13-30-9C-22-7-19-4-17-2C-24-3-31 0-38 5C-28 3-22 4-17 5C-20 8-24 11-29 12C-16 14-4 9 4 0Z" '
            f'fill="url(#m)" stroke="{FIRE}" stroke-width=".8"><animateTransform attributeName="transform" type="rotate" '
            f'values="-14;14;-14" dur="1.1s" repeatCount="indefinite"/></path>')
    o.append(fly(tail, SEGS * GAP))
    for i in range(SEGS, 0, -1):
        u = i / SEGS
        r = 9 + 3 * math.sin(min(u / .45, 1) * math.pi / 2) if u < .45 else 12 * (1 - ((u - .45) / .55) ** 1.5) + 1.8
        s = ""
        if i in (13, 34):
            s += leg(16 if i == 13 else -16)
        if i % 2 == 0:
            s += (f'<path d="M5 {-r*.7:.1f}Q0 {-r-7:.1f}-9 {-r-6-r*.25:.1f}Q-5 {-r:.1f}-6 {-r*.6:.1f}Z" '
                  f'fill="url(#m)" stroke="{FIRE}" stroke-width=".6"/>')
        s += f'<ellipse rx="7.5" ry="{r:.1f}" fill="url(#b)" stroke="{BACK}" stroke-width=".8"/>'
        if r > 5:
            s += f'<path d="M1 {-r*.5:.1f}q5 {r*.4:.1f} 0 {r*.75:.1f}" fill="none" stroke="{GOLD}" stroke-width="1" opacity=".75"/>'
        o.append(fly(s, i * GAP))

    # đầu rồng
    wh = lambda a, b, d: (f'<path fill="none" stroke="{GOLD}" stroke-width="1.7" stroke-linecap="round" d="{a}">'
                          f'<animate attributeName="d" values="{a};{b};{a}" dur="{d}s" repeatCount="indefinite"/></path>')
    head = f'''<g transform="scale(1.18)">
<g fill="url(#m)" stroke="{FIRE}" stroke-width=".8" stroke-linejoin="round"><path d="M6-10C-4-19-16-21-29-17C-22-15-18-12-16-9C-23-11-31-8-37-2C-28-4-22-3-17 0C-24 1-29 6-32 12C-24 7-18 7-13 8C-17 11-18 15-18 20C-11 13-2 12 6 9Z">
<animateTransform attributeName="transform" type="rotate" values="-5;6;-5" dur=".9s" repeatCount="indefinite"/></path></g>
<g fill="none" stroke-linecap="round" stroke-linejoin="round"><path id="h" d="M5-11C1-20-7-25-18-26M-3-20.500C-5-26-4-29-1-32M-11-25C-15-29-16-31-16-34" stroke="{BACK}" stroke-width="5"/>
<path d="M5-11C1-20-7-25-18-26M-3-20.500C-5-26-4-29-1-32M-11-25C-15-29-16-31-16-34" stroke="{GOLD}" stroke-width="3"/></g>
<g><path d="M8 2L30 5C30 9 26 11.500 21 11.500C12 13-1 13-7 7Z" fill="{BODY}" stroke="{BACK}"/>
<path d="M9 3L28 5.500L25 8C18 8.500 13 8 9 6Z" fill="#5a0d12"/><path d="M12 6C17 4 21 8 28 3.500C25 9 17 10 12 6Z" fill="#ff8f8f"/>
<path d="M24 6l1.500-4 2 4.200z" fill="#fff"/>
<path d="M14 12Q12 18 5 20Q8 16 6 12ZM21 11.500Q20 17 15 19Q16 15 15 11.500Z" fill="url(#m)"/>
<animateTransform attributeName="transform" type="rotate" values="4 6 3;19 6 3;4 6 3" dur=".8s" repeatCount="indefinite"/></g>
<path d="M-9 8C-13-2-9-12 1-14C8-16 14-14 18-9.500C22-11 25-11 27-10C31-13 37-10 37-5C37-1 34 .8 31 1L13 2.500C9 3 5 9-1 11C-5 12-8 11-9 8Z" fill="{BODY}" stroke="{BACK}"/>
<path d="M31 1L13 2.500C15 .2 25-1.500 36-2C35 0 33 .9 31 1Z" fill="{BELLY}"/>
<path d="M29 .8l1.500 5 2.200-5.200zM22 1.500l1.200 3.300 1.600-3.500zM16 2l1 2.800 1.600-3z" fill="#fff"/>
<ellipse cx="32.500" cy="-7" rx="1.700" ry="1.200" fill="{BACK}"/>
<path d="M3-8C7-15 14-15 18-10C15-10 9-9 3-8Z" fill="{GOLD}"/>
<circle cx="11.500" cy="-6.500" r="3.900" fill="#fff" stroke="{BACK}" stroke-width=".8"/><circle cx="12.800" cy="-6.300" r="2" fill="#1b1010"/><circle cx="13.500" cy="-7.100" r=".7" fill="#fff"/>
<path d="M-6 6Q-1 3-3-4M-1 8Q4 4 2-2" fill="none" stroke="{GOLD}" stroke-width="1" opacity=".8"/>
{wh("M33-4C42-10 34-22 22-23C15-23 12-28 14-33", "M33-4C45-7 40-20 29-24C22-27 20-31 23-35", 1.4)}
{wh("M31-3C40 4 33 17 20 20C13 22 9 26 10 31", "M31-3C43 1 39 15 28 21C21 24 18 28 20 33", 1.7)}
</g>'''
    # viên ngọc bay trước miệng
    pearl = ('<circle r="17" fill="url(#g)"><animate attributeName="r" values="15;20;15" dur="1s" repeatCount="indefinite"/></circle>'
             f'<circle r="5" fill="#fff6d6" stroke="{GOLD}"/>')
    o += [fly(pearl, -66), fly(head, 0), "</svg>"]
    return "".join(o).replace("\n", "")


if __name__ == "__main__":
    is_demo = len(sys.argv) > 1 and sys.argv[1] == "--demo"
    out = (sys.argv[2] if len(sys.argv) > 2 else ".") if is_demo else "assets"
    grid, total = demo() if is_demo else fetch(os.environ["GH_LOGIN"], os.environ["GITHUB_TOKEN"])
    os.makedirs(out, exist_ok=True)
    for name, th in THEMES.items():
        with open(f"{out}/dragon-{name}.svg", "w", encoding="utf-8") as fh:
            fh.write(build(grid, total, th))
    print(f"OK: {total} contributions")
