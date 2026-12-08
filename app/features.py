from dataclasses import dataclass


@dataclass(frozen=True)
class Feature:
    slug: str
    title: str
    description: str
    planned: str
    fields: tuple[tuple[str, str], ...]
    innovation: bool = False
    enabled: bool = False


FEATURES = (
    Feature("phishing", "Phishing Detection",
            "Review suspicious emails and messages for signs of phishing.",
            "A scikit-learn classifier will provide a risk assessment with supporting signals.",
            (("Message or email text", "textarea"),), enabled=True),
    Feature("url-qr", "URL & QR Detection",
            "Inspect suspicious links and links embedded in QR codes.",
            "The app will decode QR images and use VirusTotal to check URL reputation.",
            (("Suspicious URL", "url"), ("QR image", "file")), enabled=True),
    Feature("scam-analysis", "Scam Conversation Analysis",
            "Review screenshots and conversations for scam tactics.",
            "Tesseract will extract screenshot text. Gemini will explain indicators and uncertainty.",
            (("Conversation text", "textarea"), ("Screenshot", "file")), enabled=True),
    Feature("complaint", "Complaint Report",
            "Turn incident details into a cybercrime complaint draft.",
            "Gemini will draft a report for user review. ReportLab will create the downloadable PDF.",
            (("Incident summary", "textarea"),), enabled=True),
    Feature("damage-map", "Cyber Damage Mapping",
            "Trace how a suspected incident could affect linked accounts and devices.",
            "A Cytoscape.js graph will let users explore relationships, evidence, and potential impact.",
            (("Suspected entry point", "text"), ("Potentially linked assets", "textarea")), True),
    Feature("recovery", "Adaptive Recovery Engine",
            "Follow a recovery plan that adapts as you complete actions.",
            "Recovery priorities will update based on confirmed actions, dependencies, and unresolved risks.",
            (("Incident context", "textarea"),), True),
)

FEATURES_BY_SLUG = {feature.slug: feature for feature in FEATURES}
