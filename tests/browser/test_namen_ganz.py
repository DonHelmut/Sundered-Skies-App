from hilfe import voller_tisch


def test_gegnernamen_in_reihenfolge_ganz(tisch, server):
    """Gegnerzeile kürzte „Piratenkapitän“ zu „Piratenkapitä…“, obwohl rechts Platz war."""
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    p = sl.page
    p.wait_for_timeout(3000)
    r = p.evaluate("""()=>[...document.querySelectorAll('.order .combatant.fern .who > .name')]
        .map(n=>[n.textContent.trim(), n.scrollWidth-n.clientWidth])""")
    assert r
    for name, ueber in r:
        assert ueber <= 1, (name, ueber)
