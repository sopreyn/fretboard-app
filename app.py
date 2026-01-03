import streamlit as st
import pandas as pd
import itertools

# -----------------------------
# Music theory data
# -----------------------------
MAJOR = [2, 2, 1, 2, 2, 2, 1]
MINOR = [2, 1, 2, 2, 1, 2, 2]
MIXOLYDIAN = [2, 2, 1, 2, 2, 1, 2]
DORIAN = [2, 1, 2, 2, 2, 1, 2]
PHRYGIAN = [1, 2, 2, 2, 1, 2, 2]

MAJOR_PENT = [2, 2, 3, 2, 3]
MINOR_PENT = [3, 2, 2, 3, 2]

NOTES_FLAT = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
NOTES_SHARP = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

MODE_TO_PATTERN = {
    "major": MAJOR,
    "minor": MINOR,
    "mixolydian": MIXOLYDIAN,
    "dorian": DORIAN,
    "phrygian": PHRYGIAN,
    "major pentatonic": MAJOR_PENT,
    "minor pentatonic": MINOR_PENT,
}

STANDARD_TUNINGS = {
    ("guitar", "Standard (EADGBE)"): ["E", "A", "D", "G", "B", "E"],
    ("bass", "Standard (EADG)"): ["E", "A", "D", "G"],
    ("violin", "Standard (GDAE)"): ["G", "D", "A", "E"],
    ("guitar", "Drop D (DADGBE)"): ["D", "A", "D", "G", "B", "E"],
}

# -----------------------------
# Helpers (ported from your code)
# -----------------------------
def note_correct(note: str) -> str:
    note = note.strip()
    fixes = {"Fb": "E", "E#": "F", "B#": "C", "Cb": "B"}
    return fixes.get(note, note)

def normalize_note(note: str) -> str:
    # Make input like "db" -> "Db", "c#" -> "C#"
    note = note.strip()
    if not note:
        return note
    if len(note) == 1:
        return note.upper()
    return note[0].upper() + note[1:]

def get_notes(semitone: str):
    return NOTES_SHARP if semitone == "sharp" else NOTES_FLAT

def key_finder(root: str, semitone: str, mode: str):
    notes = get_notes(semitone)
    pattern = MODE_TO_PATTERN[mode]
    desired = [root]
    x = 0

    # pentatonics: want 5 notes total => 4 additions
    limit = 4 if "pentatonic" in mode else 6

    for i in range(limit):
        x += pattern[i]
        desired.append(notes[(notes.index(root) + x) % 12])
    return desired

def string_notes_maker(open_note: str, chromatic: list[str], frets: int = 12):
    # returns notes for frets 0..frets (inclusive)
    out = []
    start = chromatic.index(open_note)
    for i in range(frets + 1):
        out.append(chromatic[(start + i) % 12])
    return out

def build_fretboard(tuning_low_to_high: list[str], semitone: str, scale_notes: list[str], frets: int = 12):
    chromatic = get_notes(semitone)

    # Build each string (low->high), then display high->low like a real fretboard diagram
    strings = [string_notes_maker(n, chromatic, frets) for n in tuning_low_to_high]
    strings_display = list(reversed(strings))  # high string first

    # DataFrame rows = strings, cols = fret numbers
    df = pd.DataFrame(strings_display, columns=[f"F{f}" for f in range(frets + 1)])
    return df

def style_fretboard(df: pd.DataFrame, scale_notes: set[str]):
    def highlight(val):
        if val in scale_notes:
            return "background-color: rgba(255, 60, 60, 0.25); font-weight: 700;"
        return ""
    return df.style.applymap(highlight)

def validate_note(note: str, semitone: str) -> bool:
    notes = get_notes(semitone)
    return note in notes


def find_chord_shapes(tuning, chord_notes, max_reach=2):
    # Map where every target note exists on the fretboard
    string_options = []
    chord_notes_norm = [note_correct(normalize_note(n)) for n in chord_notes]

    for open_note in tuning:
        options = [None]  # 'None' represents a muted/skipped string
        chromatic = NOTES_SHARP
        start_idx = chromatic.index(note_correct(normalize_note(open_note)))

        for fret in range(16):  # Check first 15 frets for efficiency
            note_at_fret = chromatic[(start_idx + fret) % 12]
            if note_at_fret in chord_notes_norm:
                options.append(fret)
        string_options.append(options)

    valid_shapes = []
    for shape in itertools.product(*string_options):
        frets = [f for f in shape if f is not None]
        if not frets: continue

        # Constraint: The "Most Efficient" 2-fret reach
        if (max(frets) - min(frets)) <= max_reach:
            notes_played = set()
            for i, fret in enumerate(shape):
                if fret is not None:
                    start_idx = NOTES_SHARP.index(note_correct(normalize_note(tuning[i])))
                    notes_played.add(NOTES_SHARP[(start_idx + fret) % 12])

            # Ensure all input notes are actually in the shape
            if notes_played == set(chord_notes_norm):
                valid_shapes.append(shape)

    # Sort by lowest fret (position) then by tightness (spread)
    valid_shapes.sort(key=lambda x: (
    min([f for f in x if f is not None]), max([f for f in x if f is not None]) - min([f for f in x if f is not None])))
    return valid_shapes
# -----------------------------
# Streamlit UI
# -----------------------------
st.set_page_config(page_title="Fretboard Generator", layout="wide")
st.title("Fretboard Generator")
st.caption("Generate a 0–12 fretboard with scale notes highlighted (guitar, bass, violin).")

with st.sidebar:
    st.header("Settings")

    #switch between chord finder and tuning generator
    mode_type = st.radio("App Mode", ["Scale Explorer", "Chord Finder"])

    instrument = st.selectbox("Instrument", ["guitar", "bass", "violin"])

    mode = st.selectbox(
        "Mode",
        ["major", "minor", "major pentatonic", "minor pentatonic", "mixolydian", "dorian", "phrygian"],
    )

    semitone = st.radio("Display as", ["sharp", "flat"], horizontal=True)

    root_raw = st.text_input("Root note", value="C", help="Examples: C, F#, Bb, Db")
    root = note_correct(normalize_note(root_raw))

    frets = st.slider("Frets to show", min_value=12, max_value=24, value=12, step=1)

    # Tuning: presets + custom
    presets = [name for (inst, name) in STANDARD_TUNINGS.keys() if inst == instrument]
    tuning_choice = st.selectbox("Tuning", presets + ["Custom…"])

    if tuning_choice == "Custom…":
        n_strings = 6 if instrument == "guitar" else 4
        st.markdown("**Custom tuning (low → high):**")
        custom = []
        cols = st.columns(n_strings)
        for i in range(n_strings):
            with cols[i]:
                val = st.text_input(f"String {i+1}", value=(STANDARD_TUNINGS.get((instrument, presets[0]), [""]*n_strings)[i] if presets else ""),
                                    key=f"str_{i}")
                val = note_correct(normalize_note(val))
                custom.append(val)
        tuning = custom
    else:
        tuning = STANDARD_TUNINGS[(instrument, tuning_choice)]

# Validation + output
notes_list = get_notes(semitone)

errors = []
if root not in notes_list:
    errors.append(f"Root note **{root}** isn’t valid for **{semitone}** naming. Try a {'#' if semitone=='sharp' else 'b'} version.")

for idx, n in enumerate(tuning, start=1):
    if n not in notes_list:
        errors.append(f"Tuning string {idx} note **{n}** isn’t valid for **{semitone}** naming.")

if errors:
    for e in errors:
        st.error(e)
    st.stop()
if mode_type == "Scale Explorer":
    scale = key_finder(root, semitone, mode)
    st.subheader(f"{root} {mode} — Notes")
    st.write(" • ".join(scale))
    df = build_fretboard(tuning, semitone, scale, frets=frets)
    styled = style_fretboard(df, set(scale))
    st.dataframe(styled, use_container_width=True, height=420)

else:
    st.subheader("Chord Finder")
    chord_input = st.text_input("Enter Chord Notes (e.g., D, Gb, A, Db)", value="D, F#, A")
    target_notes = [n.strip() for n in chord_input.split(",") if n.strip()]

    if target_notes:
        shapes = find_chord_shapes(tuning, target_notes)
        if shapes:
            choice = st.select_slider("Select Variation", options=range(len(shapes)),
                                      format_func=lambda x: f"Shape {x + 1}")
            selected_shape = shapes[choice]

            # Visualization Logic
            df = build_fretboard(tuning, semitone, target_notes, frets=frets)


            # Custom styling to show only the specific fingering
            def highlight_chord(val, row_idx, col_idx):
                display_shape = list(reversed(selected_shape))  # Match high-to-low display
                target_fret = display_shape[row_idx]
                fret_num = int(df.columns[col_idx][1:])
                if target_fret == fret_num:
                    return "background-color: #FF3C3C; color: white; font-weight: bold;"
                return "color: #555; opacity: 0.3;"


            styled = df.style.apply(
                lambda x: [highlight_chord(val, df.index.get_loc(x.name), df.columns.get_loc(col)) for col, val in
                           x.items()], axis=1)
            st.dataframe(styled, use_container_width=True)
            st.caption(f"Fret Positions (Low to High): {selected_shape}")
        else:
            st.warning("No efficient fingerings found within a 2-fret span for these notes.")