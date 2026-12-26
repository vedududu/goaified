"""The website's style (CSS): a night-blue sky with golden sparks."""
import base64
from pathlib import Path


def _picture(name: str) -> str:
    data = base64.b64encode((Path(__file__).parent / name).read_bytes()).decode()
    return f"data:image/webp;base64,{data}"


STYLE = """
<style>
:root { --accent:#FFB450; --good:#8FD3FF; --stop:#FF7468; --ink:#F3F6F9; --muted:#A9BACA;
        --line:rgba(160,200,230,.17); --card:rgba(22,42,59,.72);
        /* the handbook in the corner: page size, and the space the chat leaves for it */
        --book-page:min(330px, calc((100vw - 720px) / 2)); --book-tall:min(calc(var(--book-page) * 1.5), calc(100vh - 275px)); --book-space:140px; }
:root.book-open { --book-space:calc(var(--book-page) * 2 + 52px); }
.stApp { background:#0B1722 url("BACKDROP") center / cover fixed; }
[data-testid="stHeader"] { background:transparent !important; pointer-events:none; } [data-testid="stHeader"] button { pointer-events:auto; }
[data-testid="stSidebar"] { background:rgba(7,17,27,.82); border-right:1px solid var(--line); }
.block-container { padding:3.2rem 2rem 3rem; max-width:1180px; }
h1 { font-weight:800 !important; letter-spacing:-.02em; }
h2, h3 { font-weight:600 !important; letter-spacing:-.015em; }

/* ----- the menu ----- */
[data-testid="stSidebarNavLink"] { min-height:46px; margin:.15rem 0; padding:.55rem .85rem; gap:.75rem; border:1px solid transparent; border-radius:13px;
    transition:background .15s, border-color .15s; }
[data-testid="stSidebarNavLink"] span, [data-testid="stSidebarNavLink"] p { font-size:1rem; font-weight:550; }
[data-testid="stSidebarNavLink"] [data-testid="stIconMaterial"] { font-size:1.35rem; color:var(--muted); }
[data-testid="stSidebarNavLink"]:hover { background:rgba(143,211,255,.09); }
[data-testid="stSidebarNavLink"][aria-current="page"] { background:linear-gradient(90deg, rgba(255,180,80,.24), rgba(255,180,80,.07)); border-color:rgba(255,180,80,.42); }
[data-testid="stSidebarNavLink"][aria-current="page"] [data-testid="stIconMaterial"] { color:var(--accent); }
[data-testid="stNavSectionHeader"] { font-size:.8rem; color:var(--muted); }

/* ----- the ask page ----- */
.block-container:has(.st-key-chat) { max-width:none; padding:.8rem 1.6rem 1.2rem; }
[data-testid="stLayoutWrapper"]:has(> .st-key-live) { position:sticky; top:.8rem; z-index:20; }
.st-key-live { padding:.5rem 1rem .4rem .6rem; border:1px solid var(--line); border-radius:22px; background:rgba(8,20,31,.95); box-shadow:0 14px 34px rgba(3,9,15,.45); }
.st-key-live { gap:0; }
.st-key-chat, [data-testid="stBottomBlockContainer"] { padding-right:var(--book-space); }
/* the chat re-wraps once and fades in, instead of re-wrapping on every frame of the book's animation */
.book-open .st-key-chat { animation:settle .5s ease-out; } @keyframes settle { from { opacity:0; } }
.st-key-chat > * { max-width:800px; margin-inline:auto; }
[data-testid="stBottom"] > div { background:transparent !important; }
[data-testid="stBottom"] { background:linear-gradient(transparent, rgba(9,21,32,.94) 45%) !important; }
[data-testid="stBottomBlockContainer"] { max-width:none; padding:1rem var(--book-space) 1.4rem 1.6rem; }
[data-testid="stBottomBlockContainer"] [data-testid="stChatInput"] { max-width:800px; margin-inline:auto; }
[data-testid="stChatInput"] > div { background:rgba(12,26,39,.95); }

.st-key-welcome { padding-top:clamp(.5rem, 5vh, 3.5rem); }
.st-key-welcome h1 { font-size:clamp(1.7rem, 3.2vw, 2.5rem); line-height:1.12; padding:0; text-align:center; }
.st-key-welcome [data-testid="stCaptionContainer"] { text-align:center; margin-bottom:.8rem; }
.st-key-welcome div[data-testid="stButton"] button { min-height:80px; padding:.75rem 1rem; justify-content:flex-start; text-align:left;
    background:var(--card); border:1px solid var(--line); transition:border-color .15s, transform .15s; }
.st-key-welcome div[data-testid="stButton"] button:hover { border-color:var(--accent); transform:translateY(-2px); }
.st-key-welcome div[data-testid="stButton"] button > div { width:100%; justify-content:flex-start; }
.st-key-welcome div[data-testid="stButton"] button p { white-space:normal; font-size:.88rem; line-height:1.4; color:var(--muted); }
.st-key-welcome div[data-testid="stButton"] button strong { display:block; color:var(--ink); font-weight:600; margin-bottom:.15rem; }

[data-testid="stChatMessage"] { background:transparent; padding:.35rem 0; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { width:fit-content; max-width:85%; margin-left:auto;
    padding:.65rem 1rem; border-radius:18px 18px 5px 18px; background:rgba(43,92,130,.75); }
[data-testid="stChatMessageAvatarUser"] { display:none; }
[data-testid="stChatMessage"] [data-testid="stText"] { font-family:inherit; font-size:1rem; line-height:1.55; white-space:pre-wrap; }
[data-testid="stChatMessage"] [data-testid="stExpander"] details { border-color:var(--line); background:rgba(9,20,31,.5); }
/* the avatar glows with the voice of the answer being read */
.speaking > [data-testid^="stChatMessageAvatar"] { background:#3A2A12; color:#FFD9A0;
    box-shadow:0 0 0 calc(2px + var(--voice, 0) * 7px) rgba(255,180,80,.30), 0 0 calc(10px + var(--voice, 0) * 34px) rgba(255,165,60,.75); }

.steps { display:grid; gap:.7rem; font-size:.86rem; }
.step { display:flex; gap:.65rem; } .step b { font-weight:600; color:var(--ink); } .step small { margin-left:.6rem; color:var(--muted); font-size:.78rem; }
.step p { margin:.1rem 0 0; color:var(--muted); font-size:.82rem; line-height:1.45; overflow-wrap:anywhere; }
.step i { flex:none; width:17px; height:17px; margin-top:.15rem; border-radius:50%; display:grid; place-items:center; background:var(--good); color:#0B1722;
    font-size:.66rem; font-weight:800; font-style:normal; }
.step.stopped i, .step.failed i { background:var(--stop); }

/* ----- other pages ----- */
.cards { display:grid; grid-template-columns:repeat(auto-fit, minmax(230px, 1fr)); gap:14px; margin:.4rem 0 1.4rem; }
.info { border:1px solid var(--line); border-radius:16px; background:var(--card); padding:1rem 1.1rem; }
.info b { display:block; margin-bottom:.3rem; color:var(--ink); font-weight:600; }
.info span { color:var(--muted); font-size:.88rem; line-height:1.5; }
.panel { border:1px solid var(--line); border-radius:20px; background:rgba(8,20,31,.8); padding:1rem 1.2rem; }
[data-testid="stMetric"] { background:var(--card); border:1px solid var(--line); border-radius:16px; padding:.9rem 1.1rem; }

/* ----- narrow screens: the book opens over the chat instead of beside it ----- */
@media (max-width:1060px) {
  :root, :root.book-open { --book-page:min(86vw, 380px); --book-tall:min(calc(var(--book-page) * 1.4), calc(100vh - 250px)); --book-space:1.2rem; }
}
@media (max-width:760px) {
  .block-container:has(.st-key-chat) { padding:3.2rem .9rem 1rem; }
  [data-testid="stBottomBlockContainer"] { padding-left:.9rem; padding-right:.9rem; }
  .st-key-chat { padding-right:0; } .st-key-welcome [data-testid="stCaptionContainer"] { display:none; }
  .st-key-welcome div[data-testid="stButton"] button { min-height:62px; padding:.5rem .9rem; }
  [data-testid="stLayoutWrapper"]:has(> .st-key-live) { top:3rem; }
}
</style>
""".replace("BACKDROP", _picture("backdrop.webp"))
