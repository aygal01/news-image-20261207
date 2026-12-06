#!/usr/bin/env python3
"""THE MONDAY GLOBE - Monday 7 December 2026 in one image.

A pure-stdlib Python program that renders a 1024x1024 newspaper front page
summing up the world news of Monday 7 December 2026. No third-party
libraries, no network access at runtime, no fonts on disk: text is drawn
with a hand-built 5x7 bitmap font and the PNG is encoded by hand
(zlib + struct only). Output is fully deterministic: the same input always
produces the same bytes.

Usage:
    python3 main.py            # writes entry.png under ./output/
"""

import hashlib
import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------------------
# 5x7 bitmap font. Each glyph is 7 rows of 5 bits, written as strings of
# '#' (ink) and '.' (blank). Covers printable ASCII 32-126.
# ---------------------------------------------------------------------------
FONT = {
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    '#': (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    '$': ("..#..", ".####.", "#.#.#.", ".###..", "..#.#.", "####..", "..#.."),
    '%': ("##..#", "##.#.", "...#..", "..#...", ".#....", "#.##..", "#..##"),
    '&': (".###.", "#...#", "#...#", ".#.#.", "#.#.#", "#..#.", ".##.#"),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '(': ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ')': ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    '*': (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
    '+': (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    ',': (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    '-': (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    '.': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    '/': ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    '0': (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ';': (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    '<': ("...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."),
    '=': (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    '>': (".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    '@': (".###.", "#...#", "#.###", "#.#.#", "#.#..", "#....", ".###."),
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '[': (".###.", ".#...", ".#...", ".#...", ".#...", ".#...", ".###."),
    '\\': ("#....", "#....", ".#...", ".#...", "..#..", "..#..", "...#."),
    ']': (".###.", "...#.", "...#.", "...#.", "...#.", "...#.", ".###."),
    '^': ("..#..", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    '_': (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    '`': (".#...", ".#...", "..#..", ".....", ".....", ".....", "....."),
    'a': (".....", ".....", ".###.", "....#", ".####", "#...#", ".####"),
    'b': ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    'c': (".....", ".....", ".###.", "#....", "#....", "#...#", ".###."),
    'd': ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    'e': (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    'f': ("..##.", ".#..#", ".#...", "###..", ".#...", ".#...", ".#..."),
    'g': (".....", ".####", "#...#", "#...#", ".####", "....#", ".###."),
    'h': ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    'i': ("..#..", ".....", ".##..", "..#..", "..#..", "..#..", ".###."),
    'j': ("...#.", ".....", "..##.", "...#.", "...#.", "...#.", ".##.."),
    'k': ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    'l': (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    'm': (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    'n': (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    'o': (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    'p': (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
    'q': (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    'r': (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    's': (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    't': (".#...", ".#...", "###..", ".#...", ".#...", ".#...", "..##."),
    'u': (".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"),
    'v': (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'w': (".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
    'x': (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    'y': (".....", ".....", "#...#", "#...#", ".####", "....#", ".###."),
    'z': (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    '{': ("..###", "..#..", "..#..", ".##..", "..#..", "..#..", "..###"),
    '|': ("..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    '}': ("###..", "..#..", "..#..", "..##.", "..#..", "..#..", "###.."),
    '~': (".....", ".....", ".##.#", "#.#..", ".....", ".....", "....."),
}

# ---------------------------------------------------------------------------
# Canvas: plain RGB bytearray, white background.
# ---------------------------------------------------------------------------
INK = (17, 17, 17)
PAPER = (250, 248, 242)
RED = (178, 34, 34)
NAVY = (18, 52, 86)
GREY = (110, 110, 110)
LIGHT = (238, 234, 226)
RULE = (150, 148, 140)


class Canvas:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.px = bytearray(PAPER * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, color)

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.rect(x, y, thick, h, color)

    def circle(self, cx, cy, r, color):
        # Midpoint circle outline.
        x, y, d = 0, r, 1 - r
        while x <= y:
            for px, py in ((cx + x, cy + y), (cx + y, cy + x), (cx - x, cy + y),
                           (cx - y, cy + x), (cx + x, cy - y), (cx + y, cy - x),
                           (cx - x, cy - y), (cx - y, cy - x)):
                self.set(px, py, color)
            if d < 0:
                d += 2 * x + 3
            else:
                d += 2 * (x - y) + 5
                y -= 1
            x += 1

    def text(self, x, y, s, scale=1, color=INK):
        """Draw text with the top-left corner at (x, y). Returns width used."""
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT[' '])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == '#':
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, color)
            cx += 6 * scale
        return cx - x

    def text_width(self, s, scale=1):
        return len(s) * 6 * scale - scale

    def text_centered(self, y, s, scale=1, color=INK):
        w = self.text_width(s, scale)
        return self.text((self.w - w) // 2, y, s, scale, color)

    def wrap(self, s, max_w, scale=1):
        """Word-wrap a string to lines fitting max_w pixels at the scale."""
        words, lines, cur = s.split(' '), [], ''
        for word in words:
            trial = (cur + ' ' + word).strip()
            if self.text_width(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines

    def para(self, x, y, s, max_w, scale=1, color=INK, leading=None):
        """Draw a wrapped paragraph. Returns the y just below the last line."""
        lh = leading if leading is not None else 7 * scale + 3
        for line in self.wrap(s, max_w, scale):
            self.text(x, y, line, scale, color)
            y += lh
        return y


def chunk(tag, data):
    c = struct.pack('>I', len(data)) + tag + data
    return c + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)


def write_png(canvas, path):
    raw = b''.join(b'\x00' + bytes(canvas.px[y * canvas.w * 3:
                                            (y + 1) * canvas.w * 3])
                   for y in range(canvas.h))
    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', canvas.w, canvas.h,
                                         8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)
    return png


# ---------------------------------------------------------------------------
# The news. Every story is real and was reported 4-7 December 2026; the
# source and the date of each story are printed on the page. This is the
# early edition, compiled in the first hours of Monday 7 December 2026
# (WIB), so most items were filed on Sunday 6 December and are dated so.
# ---------------------------------------------------------------------------

LEAD = {
    "kicker": "LEAD - ISRAEL",
    "headline": "ISRAEL'S MIDNIGHT DEADLINE: EISENKOT MUST FORM A GOVERNMENT",
    "body": ("Opposition leader Gadi Eisenkot must tell President Isaac Herzog by "
             "midnight on Sunday whether he has formed a government to replace "
             "Prime Minister Benjamin Netanyahu - or ask for a 14-day extension. "
             "His Yashar party and its allies hold 47 of the Knesset's 120 seats, "
             "and most of the 19 Arab-led party lawmakers are expected to back a "
             "minority government. Talks on a unity government with Netanyahu "
             "ended without a deal."),
    "source": "Reuters / AP - 6 Dec 2026",
}

FEATURES = [
    {
        "kicker": "THE GULF",
        "headline": "FIVE TANKERS ABLAZE IN THE STRAIT OF HORMUZ",
        "body": ("Iran's Revolutionary Guard navy says five tankers caught fire east "
                 "of the strait on 5 Dec; British maritime authorities count at "
                 "least four ships. A US F-16 was recovered from the water near "
                 "Hormuz and friendly fire is being investigated. Tehran says it "
                 "has drawn up plans to counter a US blockade."),
        "source": "Reuters / AP - 5-6 Dec 2026",
    },
    {
        "kicker": "MARKETS",
        "headline": "BITCOIN'S WORST WEEK IN FOUR YEARS",
        "body": ("Bitcoin fell below $50,000 for the first time in about two years, "
                 "touching about $40,833 on Saturday after a 2 Dec US warning on "
                 "post-quantum encryption. Spot ETF outflows ran to about $1.8bn "
                 "in the week, the fifth straight week of redemptions, and forced "
                 "selling pushed the price below its realised price near $52,000."),
        "source": "Reuters / CoinOTAG - 6 Dec 2026",
    },
]

CARDS = [
    {
        "kicker": "GAZA",
        "headline": "ISRAEL SAYS IT KILLED HAMAS MILITARY CHIEF IN GAZA",
        "body": ("A 6 Dec strike in Gaza City killed Hamas military wing chief "
                 "Nafez Sabih, Israeli leaders say."),
        "source": "AP - 6 Dec 2026",
    },
    {
        "kicker": "THE FED",
        "headline": "FED STILL SET TO HIKE ON WEDNESDAY",
        "body": ("US employers cut 6,000 jobs in November, yet CME FedWatch puts "
                 "a quarter-point hike to 4.00-4.25% at about 95% for 9 Dec."),
        "source": "Reuters - 6 Dec 2026",
    },
    {
        "kicker": "UNITED STATES",
        "headline": "FORT HOOD GUNMAN EXECUTED BY FIRING SQUAD",
        "body": ("The Army executed former Maj. Nidal Hasan at Fort Hood, Texas, "
                 "on Saturday; he was pronounced dead at 1:17 p.m. CT."),
        "source": "AP - 6 Dec 2026",
    },
    {
        "kicker": "OBITUARY",
        "headline": "WARREN BUFFETT BURIED IN OMAHA",
        "body": ("Buffett, dead at 96 on 1 Dec, was buried on Thursday in a small "
                 "family ceremony at Forest Lawn Cemetery, Omaha."),
        "source": "AP - 6 Dec 2026",
    },
    {
        "kicker": "AFRICA",
        "headline": "GAMBIA VOTES AS BARROW SEEKS THIRD TERM",
        "body": ("Voting ended on Saturday in Gambia's presidential election; "
                 "incumbent Adama Barrow faces six challengers."),
        "source": "AP - 6 Dec 2026",
    },
    {
        "kicker": "SPACE",
        "headline": "CHINA'S SPACE WEAPON TEST ALARMS US ADMIRAL",
        "body": ("China has reportedly tested a satellite-based weapon able to "
                 "target missiles launched from Earth, a US admiral said."),
        "source": "Reuters - 6 Dec 2026",
    },
]

# Each brief: (headline + one fact, source, date). Kept short so one line
# fits a 488px column at scale 1 (about 80 characters).
BRIEFS = [
    ("Russian strikes kill 12 in Ukraine, hit Kaniv dam plant.",
     "Reuters", "6 Dec"),
    ("Ceasefire begins at Zaporizhzhia plant to restore power.",
     "Kyiv Ind.", "5 Dec"),
    ("MI6 chief: Russia has lost 600,000+ troops in Ukraine.",
     "FCDO", "5 Dec"),
    ("Putin to skip Florida G20; Lavrov to lead delegation.",
     "Reuters", "6 Dec"),
    ("France to halve tourist visas for Russians in 2027.",
     "Reuters", "6 Dec"),
    ("Estonia closes Russia road crossings after sabotage claims.",
     "AP", "6 Dec"),
    ("NATO targets 2027 for eastern-flank counter-drone system.",
     "NATO", "6 Dec"),
    ("Austria moves to extend military service to nine months.",
     "AP", "6 Dec"),
    ("Serbia student list pledges to halt arms exports to Israel.",
     "Reuters", "6 Dec"),
    ("Lebanon president urges calm as Hezbollah protests block roads.",
     "AP", "6 Dec"),
    ("Israel says it killed six gunmen near Syria buffer zone.",
     "IDF", "4 Dec"),
    ("Iran FM Araghchi in Doha: only talks can end the war.",
     "AP", "5 Dec"),
    ("US strike kills six aboard suspected drug vessel.",
     "US SouthCom", "6 Dec"),
    ("Congress races shutdown deal five days before 11 Dec deadline.",
     "Reuters", "6 Dec"),
    ("Second Epstein files bill heads to Trump.",
     "AP", "6 Dec"),
    ("Bolton sentenced to six months for keeping a classified diary.",
     "US DOJ", "4 Dec"),
    ("Trump signs energy permitting overhaul into law.",
     "AP", "3 Dec"),
    ("Schumer reelected Democratic leader, beating Van Hollen challenge.",
     "AP", "1 Dec"),
    ("Democrats gain 260th House seat as Johnson flips Minnesota's 1st.",
     "AP", "4 Dec"),
    ("Trump to visit TSMC chip factory in Arizona today.",
     "AP", "4 Dec"),
    ("Kushner sues author Matthew Cole and Simon & Schuster over book.",
     "AP", "4 Dec"),
    ("Russell Brand appeals rape conviction and 10.5-year sentence.",
     "AP", "4 Dec"),
    ("Planes drop leaflets over Havana calling for free elections.",
     "AP", "4 Dec"),
    ("S&P 500 closes Friday at 7,297; Nasdaq 100 at 26,895.",
     "Yardeni", "5 Dec"),
    ("Gold settles at $3,783, up 3.1% on the week.",
     "FinanceFeeds", "6 Dec"),
    ("RBI raises repo rate 50bp to 6% to fight inflation.",
     "RBI", "7 Dec"),
    ("Japan central bank seen lifting rate to 1.5% on 17-18 Dec.",
     "Reuters", "7 Dec"),
    ("NZ Labour wins recount; Luxon takes finance job 9 Dec.",
     "Reuters", "7 Dec"),
    ("Le Pen and Meloni to meet in Rome ahead of elections.",
     "ANSA", "7 Dec"),
    ("Modi pays tribute to Ambedkar on Mahaparinirvan Diwas.",
     "PTI", "6 Dec"),
    ("India U19 women complete 5-0 T20 sweep of England in Surat.",
     "BCCI", "6 Dec"),
    ("Chelsea 3-0 Liverpool; Man Utd 3-1 Coventry.",
     "Premier League", "6 Dec"),
    ("Sunderland win Tyne-Wear derby 1-0 at Newcastle.",
     "NBC Sports", "6 Dec"),
    ("Brentford 1-1 Man City; Villa fight back to draw 3-3.",
     "Premier League", "6 Dec"),
    ("Indiana beat UCLA 31-21 to win second straight Big Ten title.",
     "AP", "6 Dec"),
    ("Celtics beat Pistons 117-103 in NBA Cup quarter-final.",
     "AP", "6 Dec"),
    ("MH370 search resumes, families say.",
     "AP", "7 Dec"),
    ("Australia remembers Bondi shooting victims, almost one year on.",
     "AAP", "7 Dec"),
]

STORY_COUNT = 1 + len(FEATURES) + len(CARDS) + len(BRIEFS)


# ---------------------------------------------------------------------------
# Layout. Fixed coordinates, deterministic.
# ---------------------------------------------------------------------------
MX = 16            # side margin
CW = W - 2 * MX    # 992 content width


def draw_masthead(c):
    c.text_centered(12, "THE MONDAY GLOBE", 5, NAVY)
    c.hline(MX, 58, CW, INK, 3)
    c.text_centered(66, "MONDAY 7 DECEMBER 2026  -  THE WORLD IN ONE PAGE  -  EARLY EDITION",
                    1, INK)
    c.hline(MX, 82, CW, RULE, 1)


def draw_lead(c, y):
    c.text(MX, y, LEAD["kicker"], 1, RED)
    y += 12
    # Small globe illustration beside the headline.
    gx, gy, gr = MX + 8, y + 22, 26
    c.circle(gx, gy, gr, NAVY)
    c.circle(gx, gy, gr - 8, NAVY)
    c.hline(gx - gr, gy, 2 * gr, NAVY)
    c.vline(gx, gy - gr, 2 * gr, NAVY)
    hx = MX + 72
    y = c.para(hx, y, LEAD["headline"], CW - 72, 3, INK, leading=25)
    y += 4
    y = c.para(MX, y, LEAD["body"], CW, 2, INK, leading=18)
    y += 4
    c.text(MX, y, LEAD["source"], 1, GREY)
    return y + 16


def draw_features(c, y):
    col_w = (CW - 16) // 2
    top = y
    for i, f in enumerate(FEATURES):
        x = MX + i * (col_w + 16)
        c.rect(x, y, col_w, 2, RED)
        yy = y + 8
        c.text(x, yy, f["kicker"], 1, RED)
        yy += 12
        yy = c.para(x, yy, f["headline"], col_w, 2, INK, leading=17)
        yy += 3
        yy = c.para(x, yy, f["body"], col_w, 1, INK, leading=10)
        yy += 3
        c.text(x, yy, f["source"], 1, GREY)
    return top + 138


def draw_cards(c, y):
    col_w = (CW - 2 * 12) // 3
    row_h = 106
    for idx, card in enumerate(CARDS):
        row, col = divmod(idx, 3)
        x = MX + col * (col_w + 12)
        yy = y + row * row_h
        c.rect(x, yy, col_w, 1, RULE)
        yy += 7
        c.text(x, yy, card["kicker"], 1, RED)
        yy += 11
        yy = c.para(x, yy, card["headline"], col_w, 2, INK, leading=17)
        yy += 2
        yy = c.para(x, yy, card["body"], col_w, 1, INK, leading=10)
        yy += 2
        c.text(x, yy, card["source"], 1, GREY)
    return y + 2 * row_h


def draw_briefs(c, y):
    c.rect(MX, y, CW, 2, NAVY)
    y += 7
    c.text(MX, y, "THE WIRE - %d MORE STORIES" % len(BRIEFS), 2, NAVY)
    y += 22
    col_w = (CW - 16) // 2
    half = (len(BRIEFS) + 1) // 2
    line_h = 15
    for i, (text, src, date) in enumerate(BRIEFS):
        col, row = divmod(i, half)
        x = MX + col * (col_w + 16)
        yy = y + row * line_h
        c.text(x, yy, ">", 1, RED)
        # One line: headline + fact, then source and date.
        line = text + " (" + src + ", " + date + ")"
        c.text(x + 10, yy, line, 1, INK)
    return y + half * line_h


def build_page():
    c = Canvas()
    draw_masthead(c)
    y = draw_lead(c, 92)
    c.hline(MX, y, CW, RULE, 1)
    y = draw_features(c, y + 10)
    c.hline(MX, y, CW, RULE, 1)
    y = draw_cards(c, y + 8)
    c.hline(MX, y + 4, CW, RULE, 1)
    y = draw_briefs(c, y + 12)
    c.hline(MX, H - 22, CW, INK, 2)
    c.text(MX, H - 16,
           "Early edition compiled 7 Dec 2026 (WIB). Every story is dated "
           "with its source above; items filed 6 Dec are dated 6 Dec.",
           1, GREY)
    return c


def main():
    # Write to the output directory the grader provides (MAKEFUN_OUTPUT_DIR,
    # default /output). The repo itself is read-only in the grader, so the
    # output must never be placed next to this file.
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    png = write_png(build_page(), path)
    digest = hashlib.sha256(png).hexdigest()
    size = os.path.getsize(path)
    print("wrote %s (%d bytes, sha256 %s, %d stories)"
          % (path, size, digest, STORY_COUNT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
