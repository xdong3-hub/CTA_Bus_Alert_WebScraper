import sqlite3

def frequency_tally(author: str, work: str, ranking: str) -> dict[tuple(str, str), int]: 
    title = ""
    if work == "":
        title = author + work
    else:
        title = author + " " + work
    con = sqlite3.connect("GreekLexicon.sqlite")
    cur = con.cursor()
    w_frequency = {}
    link = ''
    with open('Greek.abbrevs', 'r') as file:
        text = file.read()
        lines = text.split("\n")
        rows = [item.split("\t") for item in lines]
        for row in rows:
            if title == row[0]:
                link = row[2]
    parse_search = cur.execute("SELECT lemma, def FROM shortdefs WHERE lemma IN (SELECT lemma FROM parses WHERE tokenid IN (SELECT tokenid FROM tokens WHERE file = ?))", (link,))
    parsed_words = parse_search.fetchall()
    grabber = cur.execute("SELECT lex, MAX(prob) FROM parses GROUP BY tokenid HAVING tokenid IN (SELECT tokenid FROM tokens WHERE file = ?)", (link,))
    grabber_words = grabber.fetchall()
    grabber_words = [item[0] for item in grabber_words]
    parse_list = []
    for id in grabber_words:
        parse = cur.execute("SELECT lemma, def FROM shortdefs WHERE lemma IN (SELECT DISTINCT lemma FROM lexicon WHERE lexid  = ?)", (id,))
        parse_result = parse.fetchall()
        if len(parse_result) != 0:
            parse_list.append(parse_result[0])
        else:
            parse_alt = cur.execute("SELECT DISTINCT lemma FROM Lexicon WHERE lexid =?", (id,))
            alt_result = parse.fetchall()
            if len(alt_result) != 0:
                parse_list.append((alt_result[0][0], "no gloss available"))
    parsed_words.extend(parse_list)
    rank_getter = cur.execute("SELECT lookupform, rank FROM frequencies")
    rank_words = rank_getter.fetchall()

    if ranking == 'Frequency_Text':
        for word in parsed_words:
            if word in w_frequency:
                w_frequency[word] += 1
            else:
                w_frequency[word] = 1 
        tflist = {}
        for item in rank_words:
            for w in w_frequency:
                if item[0] == w[0]:
                    tflist[w] = (w_frequency[w], item[1])
        final_tflist = {k: v for k, v in sorted(tflist.items(), key=lambda item: item[1][0], reverse = True)}
        return final_tflist
    elif ranking == 'Alphabetical':
        for word in parsed_words:
            if word in w_frequency:
                w_frequency[word] += 1
            else:
                w_frequency[word] = 1 
        alist = {}
        for item in rank_words:
            for w in w_frequency:
                if item[0] == w[0]:
                    alist[w] = (w_frequency[w], item[1])
        final_alist = {k: v for k, v in sorted(alist.items(), key=lambda item: item[0][0])}
        return final_alist
    elif ranking == 'Frequency_Corpus':
        for word in parsed_words:
            if word not in w_frequency:
                for r in rank_words:
                    if word[0] == r[0]:
                        w_frequency[word] = r[1]
        final_cflist = {k: v for k, v in sorted(w_frequency.items(), key=lambda item: item[1])}
        return final_cflist

def wlist_generator(tally: dict[tuple[str, str], int], author: str, work: str, ranking: str) -> None:
    with open(f"Downloads/{author}_{work}_wordlist_{ranking}.txt", "w") as file:
        file.write(f"              {author} {work} Word Frequency Overview ({ranking})\n")
        if ranking == 'Frequency_Corpus':
            for key in tally.keys():
                file.write(f"{key[0]}   {key[1]}   {tally[key]}\n")
        else:
            for key in tally.keys():
                file.write(f"{key[0]}   {key[1]}   {tally[key][0]}   (corpus frequency: {tally[key][1]})\n")

# def main():
#     author = input("Author:\n")
#     text = input("Text: \n")
#     rank_method = input("Rank method: \n")
#     tally = frequency_tally(author, text, rank_method)
#     wlist_generator(tally, author, text, rank_method)

# if __name__=="__main__":
#     main()
