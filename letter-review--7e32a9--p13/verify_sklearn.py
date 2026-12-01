"""Optional independent implementation comparison; output is aggregate only."""
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB

from letter_review import fit, make_splits, normalize, predict, uci_rows


parts, _ = make_splits(uci_rows(None), 'letter-review-v1')
training, _, test = parts
extractor = CountVectorizer(analyzer=normalize)
learner = MultinomialNB(alpha=1)
learner.fit(extractor.fit_transform([msg for _, msg in training]), [label for label, _ in training])
reference = learner.predict_log_proba(extractor.transform([msg for _, msg in test]))
ours = fit(training)
assert list(learner.classes_) == ['ham', 'spam']
error = max(abs(predict(ours, msg)['raw_log_odds'] - (scores[1] - scores[0]))
            for (_, msg), scores in zip(test, reference))
print(f'{len(test)} test-score comparisons; maximum absolute log-odds difference = {error:.6g}')
assert error < 1e-10
