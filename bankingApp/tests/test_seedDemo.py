import seedDemo


def latest(db):
    return {CCard: (total, CLimit, utilization) for CCard, total, CLimit, utilization in db.latestCardData()}


def test_demo_data_fills_an_empty_database(db):
    seedDemo.seedDemo()
    cards = latest(db)

    assert set(cards) == {"Everyday Cashback", "Travel Rewards", "Student Card", "Retail Store Card"}
    assert len(db.allRows()) > 100

    ###Store card was paid off, cashback card got its limit increase
    assert cards["Retail Store Card"][0] == 0
    assert cards["Everyday Cashback"][1] == 4500

    ###Realistic: nobody ends up over their limit or with negative debt
    assert all(0 <= total <= CLimit for total, CLimit, utilization in cards.values())


def test_demo_ledger_matches_a_full_recalculation(db):
    ###Replaying every row from scratch must give the same totals the demo built up
    seedDemo.seedDemo()
    before = {name: state[0] for name, state in latest(db).items()}

    for name in before:
        db.recalculateCard(name)

    assert {name: state[0] for name, state in latest(db).items()} == before


def test_demo_data_is_the_same_every_run():
    assert seedDemo.demoEvents() == seedDemo.demoEvents()


def test_demo_data_never_mixes_into_existing_rows(db, add_card):
    add_card("My Card", 10, 100)

    seedDemo.seedDemo()

    assert len(db.allRows()) == 1
