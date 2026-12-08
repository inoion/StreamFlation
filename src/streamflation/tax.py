"""Tax handling. We store the price exactly as shown and record whether it includes tax.

tax_included values:
  yes_stated   - page says the price includes VAT/GST/taxes
  no_stated    - page says tax is added on top
  yes_law      - not stated, but consumer prices must be shown tax-inclusive in this country
  no_custom    - not stated; prices are customarily shown before sales tax (US, CA)
  unknown      - not stated and no clear rule (AR, where extra digital-service levies vary)
"""
import re

INCL = re.compile(r"inclui impostos|incl(?:\.|uding|udes)? (?:VAT|GST|tax|taxes|BTW|btw|moms|MwSt)|inkl\.? (?:MwSt|moms)|"
                  r"TVA incluse|TTC|IVA incluid[oa]|IVA inclus[oa]|impuestos incluidos|incl\. btw|GST inclusive|"
                  r"税込|부가세 포함|VAT 포함|termasuk PPN|รวมภาษี|כולל מע\"?מ|cu TVA inclus|ÁFA-t tartalmaz|z VAT", re.I)
EXCL = re.compile(r"\+ ?applicable taxes|plus applicable tax|plus tax|excluding tax|excl\.? (?:VAT|tax)|"
                  r"may be charged taxes|taxes may apply|sales tax|más impuestos|impuestos no incluidos|\+ ?impuestos|"
                  r"plus taxes|before tax", re.I)

LAW_INCLUSIVE = {"gb", "de", "fr", "es", "it", "nl", "pl", "se", "ch", "ro", "hu", "au", "nz", "jp", "kr", "in",
                 "sg", "il", "th", "id", "br", "mx", "cl", "co"}
CUSTOM_EXCLUSIVE = {"us", "ca"}

# Minimum national tax on digital services for countries whose prices are shown before tax.
# Used only for the clearly-labelled estimate column; sub-national rates vary.
MIN_TAX_RATE = {"us": 0.0, "ca": 0.05, "ar": 0.21}


def tax_status(service: str, cc: str, html: str) -> str:
    text = re.sub(r"<[^>]+>", " ", html)
    has_incl, has_excl = bool(INCL.search(text)), bool(EXCL.search(text))
    if has_incl and not has_excl:
        return "yes_stated"
    if has_excl and not has_incl:
        # Netflix's help page has a generic "may be charged taxes" line on every country page.
        if service == "netflix" and cc in LAW_INCLUSIVE:
            return "yes_law"
        return "no_stated"
    if cc in LAW_INCLUSIVE:
        return "yes_law"
    if cc in CUSTOM_EXCLUSIVE:
        return "no_custom"
    return "unknown"
