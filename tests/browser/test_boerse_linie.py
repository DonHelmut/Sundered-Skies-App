"""Leere Börse am Handy: Fater- und Funken-Zahl stehen in einer Spalte,
ohne zweites Münzbild (Kalle 25.12.2026)."""


def test_leere_boerse_zahlen_in_einer_spalte(tisch):
    tisch.sl()
    h = tisch.handy("Tessa")
    h.reiter("geld")
    x = h.page.evaluate("""() => [...document.querySelectorAll('.g-truhe .g-txt')]
        .map(t => Math.round(t.querySelector('b').getBoundingClientRect().left))""")
    assert len(x) == 2 and abs(x[0] - x[1]) <= 1, x
    assert h.page.locator(".g-geld-chips svg").count() == 0
