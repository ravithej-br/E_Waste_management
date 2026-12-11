import backend.db.seed as seed_module


def test_initialization_entrypoints_never_cleanup_or_create_demo_data(
    monkeypatch,
):
    class SessionStub:
        def __init__(self):
            self.committed = 0
            self.closed = False

        def commit(self):
            self.committed += 1

        def close(self):
            self.closed = True

        def rollback(self):
            raise AssertionError("Unexpected rollback")

    sessions = []

    def create_session():
        session = SessionStub()
        sessions.append(session)
        return session

    def fail_if_cleanup_called(_db):
        raise AssertionError("Initialization must not delete existing data")

    monkeypatch.setattr(seed_module, "init_database", lambda _engine: None)
    monkeypatch.setattr(seed_module, "SessionLocal", create_session)
    monkeypatch.setattr(seed_module, "seed_waste_categories", lambda _db: 0)
    monkeypatch.setattr(
        seed_module,
        "cleanup_demo_data",
        fail_if_cleanup_called,
    )

    seed_module.seed_database()
    seed_module.seed_demo_database()

    assert len(sessions) == 2
    assert all(
        session.committed == 1 and session.closed
        for session in sessions
    )
