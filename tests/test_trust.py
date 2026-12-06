from backend.core.trust import classify


def test_known_company_and_subdomains_are_trusted():
    assert classify("https://en.wikipedia.org/wiki/Artificial_intelligence").label == "Wikipedia"
    assert classify("https://www.ibm.com/topics/artificial-intelligence").label == "IBM"
    assert classify("https://learn.microsoft.com/en-us/ai/").label == "Microsoft"
    assert classify("https://docs.aws.amazon.com/index.html").label == "Amazon"


def test_suffix_rules_cover_universities_and_governments():
    university = classify("https://www.csail.mit.edu/research")
    assert university.category == "University"
    assert university.label == "mit.edu"
    government = classify("https://www.ncbi.nlm.nih.gov/pmc/articles/1")
    assert government.category == "Government"
    assert government.label == "nih.gov"


def test_untrusted_and_lookalike_hosts_are_rejected():
    assert classify("https://random-blog.example.com/ai") is None
    assert classify("https://wikipedia.org.evil.example/ai") is None
    assert classify("https://notibm.com/ai") is None
    assert classify("https://www.amazon.com/dp/B000") is None
    assert classify("not a url") is None


def test_user_generated_google_hosts_are_excluded():
    assert classify("https://sites.google.com/view/some-page") is None
    assert classify("https://cloud.google.com/ai") is not None
