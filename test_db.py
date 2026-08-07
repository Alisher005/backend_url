import asyncio
from database import init_db, async_session_maker
from repositories import UserRepository, StudentRepository, TeacherRepository, GroupRepository


async def test_database_and_repositories():
    print("Initializing Database...")
    await init_db()
    print("Database initialized successfully.")

    async with async_session_maker() as session:
        user_repo = UserRepository(session)
        student_repo = StudentRepository(session)
        teacher_repo = TeacherRepository(session)
        group_repo = GroupRepository(session)

        # 1. Create Test Admin User
        admin_user = await user_repo.create_user(
            telegram_id=10001,
            full_name="Admin Testov",
            username="admin_test",
            role="admin"
        )
        print(f"Created Admin: {admin_user}")

        # 2. Create Test Teacher User & Profile
        teacher_user = await user_repo.create_user(
            telegram_id=10002,
            full_name="Ustoz Testov",
            username="teacher_test",
            role="teacher"
        )
        teacher_profile = await teacher_repo.create_teacher(user_id=teacher_user.id)
        print(f"Created Teacher Profile: {teacher_profile}")

        # 3. Create Test Group
        group = await group_repo.create_group(name="Python Backend 101", teacher_id=teacher_profile.id)
        print(f"Created Group: {group}")

        # 4. Create Test Student User & Profile
        student_user = await user_repo.create_user(
            telegram_id=10003,
            full_name="Talaba Testov",
            username="student_test",
            role="student"
        )
        student_profile = await student_repo.create_student(
            user_id=student_user.id,
            group_id=group.id,
            coins=50,
            payment_status="paid"
        )
        print(f"Created Student Profile: {student_profile}")

        # 5. Fetch and Verify
        fetched_user = await user_repo.get_by_telegram_id(10003)
        print(f"Fetched Student User by telegram_id: {fetched_user}")
        assert fetched_user is not None
        assert fetched_user.role == "student"

    print("\nAll database & repository tests PASSED successfully!")


if __name__ == "__main__":
    asyncio.run(test_database_and_repositories())
