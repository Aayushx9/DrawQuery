"""Explainable rules. 'detected' = visible in the markup; 'inferred' = wording suggests intent."""
import re
from ..processing.html import clean, selector, inline_style

def rx(p):
    return re.compile(p, re.I)

TEXT_RULES = [
    ("Confirmshaming", "high", 0.85, rx(r"^\s*(no,? thanks?|no,|nah,?)[^.]*\b(i|i'd|i'll|i do|i don'?t|we)\b.*"),
     "The refusal option is worded to make the user feel bad.", "Use a neutral 'No thanks'."),
    ("Urgency", "medium", 0.7, rx(r"\b(hurry|act now|ends (soon|tonight|today|in)|limited time|last chance|offer expires|\d{1,2}:\d{2}(:\d{2})? (left|remaining))\b"),
     "Time pressure can push a decision. Static analysis cannot tell whether the deadline is real.", "State a real end date, or remove the pressure."),
    ("Scarcity", "medium", 0.7, rx(r"\b(only \d+ (left|remaining|in stock)|selling (out )?fast|almost (gone|sold out)|low in stock|in high demand)\b"),
     "Scarcity claims push buying. Their truth cannot be checked from the page.", "Show verified stock or remove the claim."),
    ("Social proof", "low", 0.6, rx(r"\b(\d+ (people|others|shoppers|customers) (are )?(viewing|looking|watching|bought)|just (bought|purchased)|bought this in the last)\b"),
     "Activity messages may influence choice and can be fabricated.", "Show them only when true and sourced."),
    ("Hidden cost or renewal", "high", 0.65, rx(r"\b(auto(matically)?[- ]?renews?|renews at|unless (you )?cancel|free trial.*(then|after)|service fee|processing fee)\b"),
     "A recurring or extra charge is mentioned. Check that it is as prominent as the offer.", "Show the full price next to the action."),
    ("Forced action", "high", 0.7, rx(r"\b(you must (create|sign up|register|subscribe|agree)|(create an account|sign up|subscribe) to (continue|view|read|checkout)|by continuing,? you (agree|consent))\b"),
     "The task is tied to something the user may not want.", "Offer a path without the extra step."),
    ("Misleading wording", "medium", 0.6, rx(r"\b(un)?check (this box )?(if|to).{0,40}\b(not|don'?t|no longer)\b|\bopt[- ]out of not\b"),
     "Negated wording makes the choice easy to get wrong.", "Ask positively: 'Send me emails'."),
]

def finding(category, severity, confidence, basis, evidence, tag, why, fix):
    return dict(category=category, severity=severity, confidence=confidence, basis=basis,
                evidence=evidence[:240], selector=selector(tag) if tag is not None else "text", why=why, fix=fix)

def text_findings(text, tag=None):
    return [finding(c, s, conf, "inferred", text, tag, why, fix)
            for c, s, conf, pattern, why, fix in TEXT_RULES if pattern.search(text)]

def structure_findings(soup):
    out = []
    for box in soup.find_all("input", type="checkbox"):
        if box.has_attr("checked"):
            label = box.find_parent("label") or (box.get("id") and soup.find("label", attrs={"for": box["id"]}))
            text = clean(label.get_text(" ")) if label else box.get("name", "unlabelled checkbox")
            if re.search(r"necessary|essential|remember me", text, re.I):
                continue
            out.append(finding("Preselected option", "high", 0.9, "detected", f"Checked by default: {text}", box,
                               "Consent or an extra is chosen for the user.", "Leave it unchecked."))
    for tag in soup.find_all(style=True):
        style, text = inline_style(tag), clean(tag.get_text(" "))
        tiny = re.search(r"font-size:(\d+(\.\d+)?)px", style)
        faint = re.search(r"opacity:0?\.[0-4]", style)
        money = re.search(r"\$|fee|renew|charge|cancel|per (month|year)", text, re.I)
        if money and ((tiny and float(tiny[1]) < 11) or faint or "display:none" in style):
            out.append(finding("Hidden information", "high", 0.75, "detected", text, tag,
                               "Cost or cancellation terms are styled to be hard to see.", "Use normal size and contrast."))
    return out
