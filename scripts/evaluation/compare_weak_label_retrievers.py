#!/usr/bin/env python3
"""Compare TF-IDF, BM25, and train-fitted LSA dense retrieval on weak labels.

This is lexical weak-label transfer, not a gold benchmark. LSA is a dense
low-rank embedding of TF-IDF vectors, not a pretrained neural sentence model.
"""
from __future__ import annotations
import argparse, json, re, math
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr
from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS
from sklearn.decomposition import TruncatedSVD
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import normalize

def tokens(text):
    return re.findall(r"[a-z0-9]+", str(text).lower())

def token_f1(ref, pred):
    a, b = Counter(tokens(ref)), Counter(tokens(pred))
    overlap = sum((a & b).values())
    if not overlap: return 0.0
    p, r = overlap / sum(b.values()), overlap / sum(a.values())
    return 2*p*r/(p+r) if p+r else 0.0

def lcs_len(a, b):
    if len(a) < len(b): a, b = b, a
    prev = [0] * (len(b)+1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b, 1):
            cur.append(prev[j-1]+1 if x == y else max(prev[j], cur[-1]))
        prev = cur
    return prev[-1]

def rouge_l(ref, pred):
    a, b = tokens(ref), tokens(pred)
    if not a or not b: return 0.0
    z = lcs_len(a, b); p, r = z/len(b), z/len(a)
    return 2*p*r/(p+r) if p+r else 0.0

def bm25_index(docs):
    stop = set(ENGLISH_STOP_WORDS)
    token_docs = [[w for w in tokens(x) if w not in stop] for x in docs]
    n = len(token_docs); avgdl = sum(map(len, token_docs))/n
    dfs = Counter()
    postings = defaultdict(list)
    for i, doc in enumerate(token_docs):
        counts = Counter(doc)
        for term, tf in counts.items():
            dfs[term] += 1
            postings[term].append((i, tf, len(doc)))
    idf = {w: math.log(1+(n-df+0.5)/(df+0.5)) for w, df in dfs.items()}
    def score(query):
        q = Counter(w for w in tokens(query) if w not in stop)
        out = np.zeros(n, dtype=float)
        for term in q:
            if term not in idf: continue
            for i, tf, dl in postings[term]:
                denom = tf + 1.5*(1-0.75+0.75*dl/avgdl)
                out[i] += idf[term]*(tf*2.5/denom)
        return out
    return score

def summarise(rows):
    return {"n":len(rows),
      "token_f1_mean":float(np.mean([x["token_f1"] for x in rows])),
      "rouge_l_f1_mean":float(np.mean([x["rouge_l_f1"] for x in rows])),
      "retrieval_score_mean":float(np.mean([x["retrieval_score"] for x in rows])),
      "zero_token_overlap":sum(x["token_f1"] == 0 for x in rows)}

def run(input_path, output_path):
    artifact=json.loads(input_path.read_text(encoding="utf-8"))
    if artifact.get("artifact_type")!="weak_label_research_gap_dataset" or artifact.get("evaluation_eligibility",{}).get("status")!="not_gold_benchmark_compatible":
        raise ValueError("Refusing input that is not explicitly marked as non-gold weak labels")
    records=artifact["records"]
    train=[r for r in records if r["split"]=="train"]
    if not train: raise ValueError("Empty train split")
    results={}
    vectorizer=TfidfVectorizer(lowercase=True,strip_accents="unicode",stop_words="english",
      ngram_range=(1,2),min_df=2,max_features=100000,sublinear_tf=True)
    Xtr=vectorizer.fit_transform([r["abstract"] for r in train])
    bm_score=bm25_index([r["abstract"] for r in train])
    ncomp=min(256,Xtr.shape[0]-1,Xtr.shape[1]-1)
    svd=TruncatedSVD(n_components=ncomp,random_state=42,n_iter=7)
    Etr=normalize(svd.fit_transform(Xtr))
    for split in ("validation","test"):
        ev=[r for r in records if r["split"]==split]
        if not ev: raise ValueError(f"Empty {split} split")
        train_ids={r["paper_id"] for r in train}
        if any(r["paper_id"] in train_ids for r in ev): raise ValueError("Paper ID overlap")
        def normhash(s):
            import hashlib
            return hashlib.sha256(" ".join(s.lower().split()).encode()).hexdigest()
        th={normhash(r["abstract"]) for r in train}
        if any(normhash(r["abstract"]) in th for r in ev): raise ValueError("Exact abstract overlap")
        Xev=vectorizer.transform([r["abstract"] for r in ev])
        dense=normalize(svd.transform(Xev))
        matrices={
          "tfidf":(cosine_similarity(Xev,Xtr),"cosine"),
          "bm25":(np.vstack([bm_score(r["abstract"]) for r in ev]),"BM25 score"),
          "lsa_dense_embedding":(cosine_similarity(dense,Etr),"cosine")
        }
        for method,(scores,score_name) in matrices.items():
            rows=[]
            for i, row in enumerate(ev):
                best=int(np.argmax(scores[i])); pred=train[best]["research_gap_llm_inferred"]
                ref=row["research_gap_llm_inferred"]
                rows.append({"paper_id":row["paper_id"],"generator_model":row["generator_model"],
                  "primary_category":row["primary_category"],"nearest_train_paper_id":train[best]["paper_id"],
                  "retrieval_score":float(scores[i,best]),"prediction":pred,"reference":ref,
                  "token_f1":token_f1(ref,pred),"rouge_l_f1":rouge_l(ref,pred)})
            results[f"{split}/{method}"]={"summary":summarise(rows),"score_type":score_name,"predictions":rows}
    out={"report_type":"weak_label_retrieval_comparison","scientific_status":"exploratory_weak_label_only_not_gold_evaluation",
      "source":artifact.get("source",{}),"train_count":len(train),
      "methods":{
        "tfidf":"word unigram/bigram TF-IDF cosine; min_df=2; max_features=100000; sublinear_tf",
        "bm25":"Okapi BM25 on unigram tokens; English stop words; k1=1.5; b=0.75",
        "lsa_dense_embedding":f"train-fitted TruncatedSVD dense representation of TF-IDF; {ncomp} dimensions; random_state=42; not a pretrained neural embedding"
      },
      "metrics":"Token F1 and ROUGE-L F1 compare copied LLM-inferred target text; retrieval scores are method-specific and not comparable across methods.",
      "results":results,
      "limitations":["Targets are LLM-inferred, not expert-validated.","Lexical overlap is not semantic correctness or scientific validity.",
      "LSA dense vectors are low-rank TF-IDF embeddings, not pretrained neural sentence embeddings.",
      "Provided splits are random, not chronological.","No full-text evidence grounding is evaluated."]}
    output_path.parent.mkdir(parents=True,exist_ok=True)
    output_path.write_text(json.dumps(out,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,required=True); p.add_argument("--output",type=Path,required=True)
    a=p.parse_args(); r=run(a.input,a.output)
    print(json.dumps({k:v["summary"] for k,v in r["results"].items()},indent=2))
