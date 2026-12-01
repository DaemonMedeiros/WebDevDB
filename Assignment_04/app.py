import time

from flask import Flask, render_template, request, redirect, session

app = Flask(__name__)
app.secret_key = "theMostSecretOfKeys"


def new_game(rows, cols):
    return {
        "landed": [[0] * cols for _ in range(rows)],
        "block": {"row": 0, "col": cols // 2},
    }


@app.get("/")
def display_home():
    return render_template("index.html")


@app.get("/login")
def display_login():
    return render_template("login.html")


@app.post("/play")
def start_game():
    username = request.form.get("username", "").strip()
    rows = request.form.get("rows", type=int)
    cols = request.form.get("cols", type=int)

    if not username or rows is None or cols is None \
            or not (4 <= rows <= 40) or not (4 <= cols <= 40):
        return redirect("/login")

    session["username"] = username
    session["rows"] = rows
    session["cols"] = cols
    session["game"] = new_game(rows, cols)
    session["start_time"] = time.time()

    return render_template("grid.html", rowcount=rows, colcount=cols, colour="white")


@app.get("/play")
def play_redirect():
    return redirect("/login")


@app.post("/location/<int:row>/<int:col>/<colour>")
def process_the_click(row, col, colour):
    new_colour = "white" if colour == "black" else "black"
    return render_template("snippet.html", row=row, col=col, colour=new_colour)


@app.post("/keypress")
def process_the_keypress():
    key = request.form.get("keyPressed", "")

    if "game" not in session or key not in ("ArrowLeft", "ArrowRight"):
        return "Press either left or right arrow..."

    cols = session["cols"]
    game = session["game"]
    landed = game["landed"]
    row = game["block"]["row"]
    col = game["block"]["col"]

    step = -1 if key == "ArrowLeft" else 1
    direction = "left" if step < 0 else "right"
    new_col = col + step

    message = f"You pressed the {direction} arrow."

    if not (0 <= new_col < cols) or landed[row][new_col]:
        return message

    game["block"]["col"] = new_col
    session["game"] = game

    html = message
    html += render_template("snippet.html", row=row, col=col, colour="white", oob=True)
    html += render_template("snippet.html", row=row, col=new_col, colour="black", oob=True)
    return html


@app.post("/drop_block")
def drop_block():
    if "game" not in session:
        return "", 204

    rows = session["rows"]
    cols = session["cols"]
    game = session["game"]
    landed = game["landed"]
    row = game["block"]["row"]
    col = game["block"]["col"]

    cells = []

    if row + 1 < rows and not landed[row + 1][col]:
        cells.append((row, col, "white"))
        cells.append((row + 1, col, "black"))
        game["block"]["row"] = row + 1
    else:
        landed[row][col] = 1
        full_rows = [r for r in range(rows) if all(landed[r])]
        if full_rows:
            kept = [line for r, line in enumerate(landed) if r not in full_rows]
            landed = [[0] * cols for _ in full_rows] + kept
            game["landed"] = landed
            cells = [
                (r, c, "black" if landed[r][c] else "white")
                for r in range(max(full_rows) + 1)
                for c in range(cols)
            ]

        spawn_col = cols // 2
        if landed[0][spawn_col]:
            game = new_game(rows, cols)
            session["start_time"] = time.time()
            cells = [(r, c, "white") for r in range(rows) for c in range(cols)]
        else:
            game["block"] = {"row": 0, "col": spawn_col}
            cells.append((0, spawn_col, "black"))

    session["game"] = game

    html = "".join(
        render_template("snippet.html", row=r, col=c, colour=colour, oob=True)
        for r, c, colour in cells
    )

    elapsed = int(time.time() - session["start_time"])
    html += f'<div id="second_timer" hx-swap-oob="true">Seconds: {elapsed}</div>'

    return html
