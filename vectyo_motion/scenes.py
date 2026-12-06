"""Scene catalogue: used to validate scripts and to print `vmotion scenes`."""

SCENES = {
    "title":   {"required": ["text"],  "fields": "label, text, subtitle, size (xl|l|m|s)", "use": "Hooks, big statements, transitions"},
    "kinetic": {"required": ["text"],  "fields": "text, pace", "use": "Word-by-word kinetic typography; *hot* words punch in"},
    "punch":   {"required": [],        "fields": "text or words, bgs, pace, wordBeats", "use": "One word per beat, filling the whole screen"},
    "marquee": {"required": ["rows"],  "fields": "rows, text", "use": "Giant tickers of text crossing the screen"},
    "showcase": {"required": ["items"], "fields": "label, title, subtitle, items [{video|image|html, caption, from}]", "use": "Phones and screens in 3D, playing other videos live"},
    "intro":   {"required": ["text"],  "fields": "label, text", "use": "Your logo, big, then the name of the idea"},
    "list":    {"required": ["items"], "fields": "label, title, items [[bold, detail]], style (\"bad\")", "use": "Benefits, problems, what is included"},
    "steps":   {"required": ["items"], "fields": "label, title, items [[step, detail]]", "use": "How it works in 2-4 steps"},
    "stats":   {"required": ["items"], "fields": "label, items [[value, text, detail]]", "use": "One big number at a time, counting up"},
    "screens": {"required": ["items"], "fields": "label, items [{title, text, html|image, frame (phone|laptop), url}]", "use": "Mockups or real screenshots in a device"},
    "code":    {"required": ["code"],  "fields": "title, filename, code, caption, speed", "use": "Code typed live with syntax highlighting"},
    "quote":   {"required": ["text"],  "fields": "text, author", "use": "A review or a real quote"},
    "chat":    {"required": ["items"], "fields": "title, name, status, items [[them|us, message]]", "use": "A messaging conversation"},
    "compare": {"required": ["before", "after"], "fields": "title, before {title, items}, after {title, items}", "use": "Before and after"},
    "logo":    {"required": [],        "fields": "text", "use": "Your logo, alone"},
    "outro":   {"required": [],        "fields": "label, text, subtitle, action", "use": "Call to action, logo and signature"},
}
