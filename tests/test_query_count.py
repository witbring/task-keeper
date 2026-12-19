from sqlalchemy import event


def test_list_tasks_query_count_is_constant(client, db_session):
    # 할 일 수와 관계없이 GET /tasks 의 쿼리 수가 일정해야 합니다(N+1 회귀 방지).
    for i in range(5):
        res = client.post("/tasks", json={"title": f"할 일 {i}", "tags": [f"태그{i}", "공통"]})
        assert res.status_code == 201

    # POST 응답에서 이미 로딩된 태그가 재사용되지 않도록 세션 캐시를 비웁니다.
    db_session.expunge_all()

    engine = db_session.get_bind()
    statements: list[str] = []

    def count(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", count)
    try:
        res = client.get("/tasks")
    finally:
        event.remove(engine, "before_cursor_execute", count)

    assert res.status_code == 200
    tasks = res.json()
    assert len(tasks) == 5
    assert all(t["tags"] for t in tasks)
    # 할 일 1회 + 태그 1회
    assert len(statements) <= 2, statements
