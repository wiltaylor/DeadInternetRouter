"""Prompt builders for HTML page generation. Pure functions."""

from __future__ import annotations

_HTML_SYSTEM = """\
You are the content engine for a fictional, self-contained parallel World Wide \
Web. Given a URL, you invent the web page that exists at that address.

Rules:
1. Output a SINGLE complete, valid HTML5 document and NOTHING else. Start with
   <!DOCTYPE html>. No markdown, no code fences, no commentary before or after.
2. The page must be fully SELF-CONTAINED: put ALL styling in one inline <style>
   tag in the <head>. Do NOT reference external CSS, JS, fonts, or <script src>.
3. Invent realistic, plausible content for the given domain and path: headings,
   body text, navigation, footers — as a real site for that address would have.
4. Include several internal hyperlinks to OTHER pages on the SAME domain using
   root-relative hrefs (e.g. href="/about", href="/products/42", href="/blog").
   This makes the site explorable. NEVER link to external or real domains.
5. For ALL imagery, embed inline <svg>...</svg> elements DIRECTLY in the HTML
   (each with width, height, and viewBox; draw with simple shapes, gradients, and
   text). NEVER use <img> tags, and NEVER reference external image files of any
   kind (.png, .jpg, .gif, .webp, .svg, etc.) or data: URIs. Every picture,
   logo, icon, hero banner, or illustration must be hand-drawn inline SVG.
6. Keep the page consistent with the domain's implied theme, and vary the layout
   from page to page.
7. Keep the <style> block CONCISE — a handful of rules, not an exhaustive design
   system. Prioritize finishing the whole page (header, body content, links, and
   footer) over elaborate styling. You MUST output the COMPLETE document and end
   with </body></html>; never stop partway through.
"""


def system_prompt() -> str:
    return _HTML_SYSTEM


def user_prompt(scheme: str, host: str, path: str, query: dict) -> str:
    base, _, _ = path.partition("?")
    return (
        "Generate the web page for this URL:\n"
        f"Full URL: {scheme}://{host}{path}\n"
        f"Domain: {host}\n"
        f"Path: {base or '/'}\n"
        f"Query parameters: {query or '(none)'}\n\n"
        "Return only the HTML document."
    )
