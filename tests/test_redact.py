from tonebank.redact import compile_names, redact


def test_email_url_phone_money():
    t = "Mail sam.jones+x@example.com or see https://shop.example/menu?x=1 and www.example.com, call 07700 900123 or +44 20 7946 0958."
    out = redact(t)
    assert "[email]" in out and out.count("[url]") == 2 and out.count("[phone]") == 2
    assert "@" not in out and "7700" not in out and "7946" not in out


def test_bare_domain():
    assert redact("see crumbandco.example/menu now") == "see [url] now"


def test_money_forms():
    for s in ["£120", "$1,200.50", "€5k", "120 pounds", "USD 40", "20 quid", "£1,200,000"]:
        assert redact(f"cost {s} total") == "cost [amount] total", s


def test_not_money_or_phone():
    for s in [
        "under 30 words",
        "on 2026-03-02",
        "version 3",
        "in 4 conversations",
        "12/05/2026",
        "top ten items",
        "v1.25",
        "1,500 not 1500",
        "line spacing 1.15",
        "12.03.2026",
        "03/12/2026",
        "4.50",
        "10 20 30 40",
        "5k",
    ]:
        assert redact(s) == s, s


def test_names_whole_word_case_insensitive():
    out = redact("Hi Sam, Samuel and sam's cat; Anne-Marie too", ["Sam", "Anne-Marie"])
    assert out == "Hi [name], Samuel and [name]'s cat; [name] too"
    assert compile_names([]) is None and compile_names(["", "  "]) is None


def test_idempotent():
    once = redact("a@example.com £5 07700 900123 Sam", ["Sam"])
    assert redact(once, ["Sam"]) == once
