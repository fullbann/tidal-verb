#!/usr/bin/env python3
"""gui_builder.py - build structured desktop layouts (GUI-Popout.json, GUI-ProgramEdit.json) in a few lines.

Writing a scripted layout by hand is hundreds of lines of nested JSON, which pushes layouts towards one flat page
of knobs. This module gives the building blocks of a navigable layout instead (docs/desktop-gui.md section 2):

    panels with headings          panel(), text()
    standard control cells        knob_cell(), fader_cell(), toggle_cell(), combo_cell(), segmented()
    tabs that switch content      tabs() + group(..., when=L.on_tab(id, i))         (pages, tabbed sections)
    "..." detail panels           more_button() + group(..., when=L.on_tab(id, 0/1))
    content that follows a mode   group(..., when=L.when(param, choice))
    reusable sections             define() + use(name, rect, handles={"Rate": "LFO Rate", ...})

Every function returns a LIST of pieces: combine them with + and collect them in one list for save().
Parameters are given by NAME (from build/params.json), every bound Label gets a valid handle, and the file's
replacementStrings are filled in for every choice and bool parameter it shows (so drop-downs, segmented switches
and switches work). Coordinates are design pixels; save(..., scale=0.5) draws the window at half size (the 2x rule).

Example (examples/SimpleSynth/gui_layout.py is a complete one):

    import sys; sys.path.insert(0, "tools")
    from gui_builder import Layout
    L = Layout("plugins/MyPlugin/build/params.json", accent="ffd31145")
    root = []
    root += L.panel(24, 24, 600, 400, "OSCILLATOR")
    root += L.tabs("osc", ["OSC 1", "OSC 2"], 360, 32, 120, 44)
    root += L.group(L.knob_cell("Osc1 Level", 0, 0), 40, 100, 160, 200, when=L.on_tab("osc", 0))
    root += L.group(L.knob_cell("Osc2 Level", 0, 0), 40, 100, 160, 200, when=L.on_tab("osc", 1))
    L.save("plugins/MyPlugin/assets/GUI-Popout.json", "My Plugin", root, 1400, 900, scale=0.5)

Then build and look at it: python tools/preview_ui.py plugins/MyPlugin (it also draws every tab state).
Standard library only. Python 3.9+.
"""

import json
import os

KIT = {   # UI kit images (tools/make_ui_kit.py): file, frame size, frames
    "knob_uni": ("knob_uni.png", (90, 90), 127), "knob_bi": ("knob_bi.png", (90, 90), 127),
    "knob_small_uni": ("knob_small_uni.png", (56, 56), 127), "knob_small_bi": ("knob_small_bi.png", (56, 56), 127),
    "fader_h_uni": ("fader_h_uni.png", (248, 36), 127), "fader_h_bi": ("fader_h_bi.png", (248, 36), 127),
    "fader_v_uni": ("fader_v_uni.png", (36, 160), 127), "fader_v_bi": ("fader_v_bi.png", (36, 160), 127),
}


class Layout:
    def __init__(self, params_json, accent="ffd31145", text="ffe6e6e6", dim="ff9a9a9e", background="ff141415",
                 panel="ff232325", rule="ff3a3a3c", font="Titillium Web"):
        """accent: headings, selected tabs and segments, the kit's arcs; text: values; dim: control names."""
        with open(params_json, encoding="utf-8") as f:
            self.params = json.load(f)["params"]
        self.by_name = {p["name"]: p for p in self.params}
        self.accent, self.text_colour, self.dim, self.background = accent, text, dim, background
        self.panel_colour, self.rule_colour, self.font = panel, rule, font
        self.defs = {}          # component name -> definition
        self.used = set()       # parameter indices shown
        self.locals = {}        # selector id -> number of states
        self.images = set()
        self._n = 0

    # ---- handles -------------------------------------------------------------------------
    def handle(self, param):
        """'Cutoff' or 'Parameter 11' or 11 -> 'Parameter 11' (and remember it is shown)."""
        if isinstance(param, int):
            idx = param
        elif isinstance(param, str) and param.startswith("Parameter "):
            idx = int(param.split()[1])
        elif param in self.by_name:
            idx = self.by_name[param]["index"]
        else:
            raise KeyError("no parameter named %r (names are in build/params.json)" % param)
        self.used.add(idx)
        return "Parameter %d" % idx

    def choices(self, param):
        p = self.params[int(self.handle(param).split()[1])]
        return p.get("choices") or []

    def when(self, param, choice):
        """Visibility: only while a choice/bool parameter is at `choice` (a name or an index)."""
        ch = self.choices(param)
        i = ch.index(choice) if isinstance(choice, str) else int(choice)
        return "IndexedEnabling/%d/%d/%s" % (i, max(2, len(ch)), self.handle(param))

    def on_tab(self, selector, index):
        """Visibility: only while UI selector `selector` (made by tabs() or more_button()) is at `index`."""
        n = self.locals.get(selector)
        if n is None:
            raise KeyError("selector %r is not defined yet: call tabs() or more_button() first" % selector)
        return "IndexedEnabling/%d/%d/Local/%d/%s" % (index, n, n, selector)

    # ---- JSON shapes ---------------------------------------------------------------------
    def _style(self, size, colour, weight="Regular", just="horizontallyCentred verticallyCentred", case="Original"):
        return {"version": 1, "font": {"version": 1, "name": self.font, "style": weight, "height": float(size)},
                "colour": colour, "justification": just, "case": case}

    @staticmethod
    def _entry(name, type_, data, rect, remap=None, when=None, hide_invalid=False):
        x, y, w, h = rect
        bounds = {"version": 2 if when else 1, "acceptsHWFocus": "No",
                  "showWhenDataModelInvalid": "Hide" if hide_invalid else "Show", "whenVisible": "Always",
                  "boundsType": "Absolute", "bounds": "%g %g %g %g" % (x, y, w, h)}
        if when:
            bounds["additionalInvalidatingHandles"] = list(when) if isinstance(when, (list, tuple)) else [when]
        return {"version": 2, "componentData": {"version": 1, "name": name, "type": type_, "data": data},
                "handle remapping": {"version": 1, "map": [{"key": k, "value": v} for k, v in (remap or {}).items()]},
                "bounds": bounds}

    @staticmethod
    def _definition(children, colour="0"):
        side = {"version": 1, "colour": colour, "image": ""}
        return {"version": 2, "actions": [], "backgroundData": {"version": 1, "focussed": dict(side), "unfocussed": dict(side)},
                "ignoreMousePresses": False, "disableCoarseDataWheel": False, "componentsData": children}

    def _bound(self, param):
        """remap for a widget bound to a parameter, or to 'Data' of the enclosing reusable section."""
        if isinstance(param, str) and param.startswith("@"):
            return {"Data": param[1:]}           # a named handle of a reusable section (see define())
        return {"Data": self.handle(param)}

    # ---- basic pieces --------------------------------------------------------------------
    def text(self, text, x, y, w, h, size=26, colour=None, weight="Regular", just="left verticallyCentred",
             case="Original", when=None):
        """Fixed text. Bound to Parameter 0 so it draws (a Label shows nothing while its handle is invalid)."""
        data = {"version": 1, "textStyle": self._style(size, colour or self.text_colour, weight, just, case),
                "type": "Text", "handleName": "Data", "text": text}
        return [self._entry("text " + text, "Label", data, (x, y, w, h), {"Data": "Parameter 0"}, when)]

    def name(self, param, x, y, w, h, size=24, colour=None, just="horizontallyCentred verticallyCentred", when=None):
        data = {"version": 1, "textStyle": self._style(size, colour or self.dim, "SemiBold", just, "Upper Case"),
                "type": "Name", "handleName": "Data"}
        return [self._entry("name", "Label", data, (x, y, w, h), self._bound(param), when, True)]

    def value(self, param, x, y, w, h, size=24, colour=None, just="horizontallyCentred verticallyCentred", when=None):
        data = {"version": 1, "textStyle": self._style(size, colour or self.text_colour, "Regular", just),
                "type": "Value", "handleName": "Data"}
        return [self._entry("value", "Label", data, (x, y, w, h), self._bound(param), when, True)]

    def rect(self, x, y, w, h, colour, when=None):
        return [self._entry("rect", "Image", {"version": 2, "imageType": "Regular", "colour": colour, "image": ""},
                           (x, y, w, h), None, when)]

    def image(self, path, x, y, w, h, when=None):
        self.images.add(path)
        return [self._entry(path, "Image", {"version": 2, "imageType": "Regular", "colour": "0", "image": path},
                           (x, y, w, h), None, when)]

    def knob(self, param, x, y, kind="knob_uni", when=None):
        f, (w, h), frames = KIT[kind]
        self.images.add(f)
        data = {"version": 3, "sliderStyle": "Vertical", "sensitivityScale": 1, "filmStrip": f, "numFrames": frames,
                "showsTooltip": False, "handleName": "Data"}
        return [self._entry("knob", "GuiKnob", data, (x, y, w, h), self._bound(param), when, True)]

    def fader(self, param, x, y, kind="fader_h_uni", when=None):
        f, (w, h), frames = KIT[kind]
        self.images.add(f)
        data = {"version": 3, "sliderStyle": "Vertical" if w < h else "Horizontal", "sensitivityScale": 1,
                "filmStrip": f, "numFrames": frames, "showsTooltip": False, "handleName": "Data"}
        return [self._entry("fader", "GuiKnob", data, (x, y, w, h), self._bound(param), when, True)]

    def toggle(self, param, x, y, when=None):
        self.images.update(("toggle_on.png", "toggle_off.png"))
        data = {"version": 2, "onImage": "toggle_on.png", "offImage": "toggle_off.png", "buttonId": 1,
                "numButtonsInGroup": 1, "handleName": "Data", "gestureBehaviour": "Instant"}
        return [self._entry("toggle", "GuiButton", data, (x, y, 64, 32), self._bound(param), when, True)]

    def combo(self, param, x, y, w=200, h=44, when=None):
        data = {"version": 1, "textStyle": self._style(24, self.text_colour), "style": "outlined",
                "backgroundColour": "0", "gap": 0, "handleName": "Data"}
        return [self._entry("menu", "GuiComboBox", data, (x, y, w, h), self._bound(param), when, True)]

    # ---- cells: name on top, control, value below (160 wide, 200 tall unless stated) ----------
    # label="ATTACK" shows fixed text instead of the parameter's own name (when a tab or heading already says
    # what the control belongs to, e.g. "AMP" + "ATTACK" rather than "AMP ATTACK").
    def _title(self, param, label, x, y, w, when, just="horizontallyCentred verticallyCentred"):
        if label is None:
            return self.name(param, x, y, w, 34, just=just, when=when)
        return self.text(label, x, y, w, 34, 24, self.dim, "SemiBold", just=just, case="Upper Case", when=when)

    def knob_cell(self, param, x, y, kind="knob_uni", w=160, when=None, label=None):
        f, (kw, kh), _ = KIT[kind]
        return (self._title(param, label, x, y, w, when) + self.knob(param, x + (w - kw) / 2, y + 40, kind, when) +
                self.value(param, x, y + 46 + kh, w, 32, when=when))

    def small_knob_cell(self, param, x, y, bipolar=False, w=120, when=None, label=None):
        return self.knob_cell(param, x, y, "knob_small_bi" if bipolar else "knob_small_uni", w, when, label)

    def fader_cell(self, param, x, y, vertical=True, bipolar=False, w=None, when=None, label=None):
        kind = ("fader_v_" if vertical else "fader_h_") + ("bi" if bipolar else "uni")
        f, (fw, fh), _ = KIT[kind]
        w = w or (max(fw, 90) if vertical else fw)
        return (self._title(param, label, x, y, w, when) + self.fader(param, x + (w - fw) / 2, y + 40, kind, when) +
                self.value(param, x, y + 46 + fh, w, 32, when=when))

    def toggle_cell(self, param, x, y, w=160, when=None, label=None):
        return (self._title(param, label, x, y, w, when) + self.toggle(param, x + (w - 64) / 2, y + 70, when) +
                self.value(param, x, y + 136, w, 32, when=when))

    def combo_cell(self, param, x, y, w=200, when=None, label=None):
        return self._title(param, label, x, y, w, when) + self.combo(param, x, y + 64, w, 44, when)

    def segmented(self, param, x, y, seg_w=None, seg_h=40, labels=None, when=None, title=True, label=None):
        """A choice/bool parameter as a row of segments (2 to 5 choices): click one to select it."""
        ch = labels or self.choices(param)
        n = len(ch)
        if not 2 <= n <= 5:
            raise ValueError("segmented() needs 2 to 5 choices; %r has %d (use combo())" % (param, n))
        seg_w = seg_w or {2: 122, 3: 80, 4: 66, 5: 56}[n]
        self.images.update(("tab_on.png", "tab_off.png"))
        out = self._title(param, label, x, y, seg_w * n, when, "left verticallyCentred") if title else []
        top = y + (40 if title else 0)
        out += self.rect(x, top, seg_w * n, seg_h, "ff2a2a2d", when)
        for i, c in enumerate(ch):
            out += self.text(c, x + i * seg_w, top, seg_w, seg_h, 22, self.text_colour,
                             just="horizontallyCentred verticallyCentred", when=when)
            data = {"version": 2, "onImage": "tab_on.png", "offImage": "tab_off.png", "buttonId": i,
                    "numButtonsInGroup": n, "handleName": "Data", "gestureBehaviour": "Instant"}
            out.append(self._entry("segment %s" % c, "GuiButton", data, (x + i * seg_w, top, seg_w, seg_h),
                                   self._bound(param), when, True))
        return out

    # ---- structure -----------------------------------------------------------------------
    def panel(self, x, y, w, h, title=None, when=None, colour=None):
        """A section: a lighter rectangle, its heading inside the top edge and a hairline rule under it."""
        out = self.rect(x, y, w, h, colour or self.panel_colour, when)
        if title:
            out += self.text(title, x + 20, y + 10, w - 40, 36, 24, self.accent, "SemiBold", when=when)
            out += self.rect(x + 20, y + 52, w - 40, 2, self.rule_colour, when)
        return out

    def tabs(self, selector, labels, x, y, w=160, h=56, when=None):
        """Tab buttons that switch content: a UI-only selector Local/<n>/<selector> (not saved, not automatable).
        Show content per tab with group(..., when=L.on_tab(selector, i))."""
        n = len(labels)
        self.locals[selector] = n
        self.images.update(("tab_on.png", "tab_off.png"))
        out = []
        for i, lab in enumerate(labels):
            out += self.text(lab, x + i * w, y, w, h, 24, self.text_colour, "SemiBold",
                             just="horizontallyCentred verticallyCentred", when=when)
            data = {"version": 2, "onImage": "tab_on.png", "offImage": "tab_off.png", "buttonId": i,
                    "numButtonsInGroup": n, "handleName": "Local/%d/%s" % (n, selector), "gestureBehaviour": "Instant"}
            out.append(self._entry("tab %s" % lab, "GuiButton", data, (x + i * w, y, w, h), None, when))
        return out

    def more_button(self, selector, x, y, when=None):
        """A '...' toggle (selector with 2 states): show the compact content with on_tab(selector, 0) and the
        detail content with on_tab(selector, 1), in the same area."""
        self.locals[selector] = 2
        self.images.update(("more_on.png", "more_off.png"))
        data = {"version": 2, "onImage": "more_on.png", "offImage": "more_off.png", "buttonId": 1,
                "numButtonsInGroup": 1, "handleName": "Local/2/%s" % selector, "gestureBehaviour": "Instant"}
        return [self._entry("more " + selector, "GuiButton", data, (x, y, 48, 32), None, when)]

    def group(self, children, x, y, w, h, when=None, name=None, colour="0"):
        """Wrap pieces (positioned relative to the group) into one component placed at x, y; `when` hides the whole
        group (a tab's or detail panel's content). A non-transparent `colour` covers whatever is underneath."""
        self._n += 1
        cname = name or "group%d" % self._n
        self.defs[cname] = self._definition(list(children), colour)
        return [self._entry(cname, cname, {"version": 1, "handleName": "Data"}, (x, y, w, h), None, when)]

    def define(self, name, children, colour="0"):
        """A reusable section. Inside it, bind widgets to named handles with '@Name' instead of a parameter:
        L.define("adsr", L.fader_cell("@A", 0, 0) + ...); then place it with use()."""
        self.defs[name] = self._definition(list(children), colour)
        return name

    def use(self, name, x, y, w, h, handles, when=None):
        """Place a reusable section, mapping its named handles to parameters: handles={"A": "Amp Attack", ...}."""
        remap = {k: self.handle(v) for k, v in handles.items()}
        return [self._entry(name, name, {"version": 1, "handleName": next(iter(remap))}, (x, y, w, h), remap, when)]

    # ---- output --------------------------------------------------------------------------
    def save(self, path, title, children, width, height, scale=0.5, root_name=None):
        """Write the layout: one tab (no pages on the desktop: navigate with tabs() and groups instead)."""
        root = root_name or title
        self.defs[root] = self._definition(list(children), self.background)
        reps = []
        for idx in sorted(self.used):
            ch = self.params[idx].get("choices") or []
            if ch:
                reps.append({"key": "Parameter %d" % idx, "value": ch})
        page = {"pageData": {
            "version": 1,
            "componentDefinitions": {"version": 2, "importFiles": [],
                                     "localComponentDefinitions": [{"key": k, "value": v} for k, v in self.defs.items()]},
            "replacementStrings": reps,
            "info": {"version": 1, "type": "CompleteDescription"},
            "tabs": [{"version": 3, "tabName": title, "fnKeyIndex": 0, "fnKeySubIndex": 0, "qlinkBoundsData": [],
                      "componentName": root, "initialSize": "0 0 %d %d" % (width, height), "scale": scale}]}}
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(page, f, indent=1)
            f.write("\n")
        shown = len(self.used)
        print("wrote %s: %d x %d design px (%d x %d on screen), %d parameters, %d selector%s, needs images: %s"
              % (path, width, height, width * scale, height * scale, shown, len(self.locals),
                 "" if len(self.locals) == 1 else "s", ", ".join(sorted(self.images))))
        return path
