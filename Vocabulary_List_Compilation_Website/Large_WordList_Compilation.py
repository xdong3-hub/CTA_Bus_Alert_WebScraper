"""
Run this script for batch generation of word lists by authors only when 
there are updates to the Logeion database. Un-comment the main function 
to run the script 
"""

import sqlite3

def individual_text_query(link):
    con = sqlite3.connect("GreekLexicon.sqlite")
    cur = con.cursor()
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
    return parsed_words, rank_words


def tally_by_author(empty_dict, total_parsed_words, total_rank_words):
    for word in total_parsed_words:
        if word in empty_dict:
            empty_dict[word] += 1
        else:
            empty_dict[word] = 1 
    updated_dict = {}
    for item in total_rank_words:
        for w in empty_dict:
            if item[0] == w[0]:
                updated_dict[w] = (empty_dict[w], item[1])
    return updated_dict

def preference_reordering(compiled_dict, ranking):
    if ranking == 'Frequency_Text':
        frequency_dict = {k: v for k, v in sorted(compiled_dict.items(), key=lambda item: item[1][0], reverse = True)}
        return frequency_dict
    elif ranking == 'Alphabetical':
        alphabetical_dict= {k: v for k, v in sorted(compiled_dict.items(), key=lambda item: item[0][0])}
        return alphabetical_dict
    elif ranking == 'Frequency_Corpus':
        corpus_dict = {k: v for k, v in sorted(compiled_dict.items(), key=lambda item: item[1][1])}
        return corpus_dict

def author_wlist_generator(tally: dict[tuple[str, str], int], author: str, ranking: str) -> None:
    with open(f"Large_Downloads/{ranking}/{author}_wordlist_{ranking}.txt", "w") as file:
        file.write(f"              {author} Word Frequency Overview ({ranking})\n")
        if ranking == 'Frequency_Corpus':
            for key in tally.keys():
                file.write(f"{key[0]}   {key[1]}   {tally[key][1]}\n")
        else:
            for key in tally.keys():
                file.write(f"{key[0]}   {key[1]}   {tally[key][0]}   (corpus frequency: {tally[key][1]})\n")

def batch_wlist_by_author():
    ranking_options = ['Frequency_Text', 'Alphabetical', 'Frequency_Corpus']
    files_by_authors = {}
    with open('Greek.abbrevs', 'r') as file:
        text = file.read()
        lines = text.split("\n")
        rows = [item.split("\t") for item in lines]
        for row in rows:
            author_text = row[0].split()
            if len(author_text) != 0:
                if author_text[0] not in files_by_authors:
                    files_by_authors[author_text[0]] = []
                    files_by_authors[author_text[0]].append(row[2])
                else:
                    files_by_authors[author_text[0]].append(row[2])

    for option in ranking_options:
        for author in files_by_authors:
            compiled_total = {}
            total_parsed_words = []
            total_rank_words = []
            for link in files_by_authors[author]:
                parsed_words, rank_words = individual_text_query(link)
                total_parsed_words.extend(parsed_words)
                total_rank_words.extend(rank_words)
            compiled_author_tally = tally_by_author(compiled_total, total_parsed_words, total_rank_words)
            ranked_author_tally = preference_reordering(compiled_author_tally, option)
            author_wlist_generator(ranked_author_tally, author, option)


# def main():
#     # batch_wlist_by_author() 

# if __name__=="__main__":
#     main()
