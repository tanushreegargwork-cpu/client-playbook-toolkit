"""Reply and handoff template library. Plain text templates in replies/ with {placeholders}.
fill() refuses to produce text while any placeholder is empty, so a draft never goes out with a hole in it.
It only fills text. It never sends anything. A person reads every draft."""
import pathlib, re, sys

FOLDER = pathlib.Path(__file__).resolve().parent / "replies"
FIELD = re.compile(r"\{([a-z_]+)\}")

def names():
    return sorted(p.stem for p in FOLDER.glob("*.txt"))

def load(name):
    path = FOLDER / f"{name}.txt"
    if not path.is_file(): raise KeyError(f"no template called {name}")
    return path.read_text()

def fields(name):
    seen = []
    for f in FIELD.findall(load(name)):
        if f not in seen: seen.append(f)
    return seen

def fill(template, /, **values):
    text = load(template)
    missing = [f for f in fields(template) if not str(values.get(f, "")).strip()]
    if missing: raise ValueError("missing: " + ", ".join(missing))
    return FIELD.sub(lambda m: str(values[m.group(1)]).strip(), text)

if __name__ == "__main__":
    if len(sys.argv) == 1:
        for n in names(): print(n, "->", ", ".join(fields(n)))
    else:
        print(*fields(sys.argv[1]), sep="\n")
