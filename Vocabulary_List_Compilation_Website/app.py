from Word_List import frequency_tally, wlist_generator
from flask import Flask, render_template, request, send_file, session, abort
from flask_session import Session
import json

# from string import ascii_letters, digits
# ALLOWED_VALS = ascii_letters + digits + "."

app = Flask(__name__)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

with open("./bibliography.json") as f:
        data = json.load(f)
collection = data["Text"]
author_check = list(collection.keys())
text_check = {k: [s["code"]for s in v] for k, v in collection.items()}
for author in text_check:
    if len(text_check[author]) > 1 or text_check[author][0] != '':
        text_check[author].append('')

@app.route("/", methods = ['GET','POST'])
def index():
    if request.method == 'POST':
        try:
            author = request.form['author']
            text = request.form['text']
            # FIlter out the strings
            # author = filter_string(author)
            # text = filter_string(text)
            rank_method = request.form['rank_method']
            # print((author, text))
        # except Exception as e:
        #     print(e)
        except:
            abort(400)
        else:
            if author not in author_check:
                abort(400)
            else:
                text_input_check = text_check[author]
                if text not in text_input_check:
                    abort(400)
                else:
                    session["author"] = author
                    session["text"] = text
                    session["rank_method"] = rank_method
                    if text != '' or text_check[author][0] == '':
                        tally = frequency_tally(author, text, rank_method)
                        wlist_generator(tally, author, text, rank_method)
        return render_template("download.html")
    return render_template("index.html")

@app.route("/bibliography.json")
def json_load():
    with open("./bibliography.json") as f:
        data = json.load(f)
    return data



# def filter_string(string: str) -> str:
#     return "".join(filter(lambda x: x in ALLOWED_VALS, string))

@app.route("/download")
def download():
    author = session.get("author")
    text = session.get("text")
    rank_method = session.get("rank_method")
    if text != '' or text_check[author][0] == '':
        file_path = f"Downloads/{author}_{text}_wordlist_{rank_method}.txt"
        return send_file(file_path, as_attachment=True)
    else:
        file_path = f"Large_Downloads/{rank_method}/{author}_wordlist_{rank_method}.txt"
        return send_file(file_path, as_attachment=True)


if __name__ == "__main__": 
    app.run(debug=True)
  