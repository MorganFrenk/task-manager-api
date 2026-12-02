from tasks.models import Task


def test_new_task_is_open(task):
    assert task.completed_at is None
    assert task.is_completed is False


def test_mark_completed_sets_timestamp(task):
    task.mark_completed()

    task.refresh_from_db()
    assert task.is_completed is True
    assert task.completed_at is not None


def test_mark_completed_twice_keeps_first_timestamp(task):
    task.mark_completed()
    first_completed_at = task.completed_at

    task.mark_completed()

    task.refresh_from_db()
    assert task.completed_at == first_completed_at


def test_reopen_clears_timestamp(task):
    task.mark_completed()

    task.reopen()

    task.refresh_from_db()
    assert task.completed_at is None


def test_visible_to_returns_authored_and_assigned_tasks(author, assignee, stranger):
    authored = Task.objects.create(title="Authored", author=author)
    assigned = Task.objects.create(title="Assigned", author=stranger, assignee=author)
    Task.objects.create(title="Foreign", author=stranger, assignee=assignee)

    visible = set(Task.objects.visible_to(author))

    assert visible == {authored, assigned}


def test_deleting_assignee_keeps_task_unassigned(task, assignee):
    assignee.delete()

    task.refresh_from_db()
    assert task.assignee is None
