from sqlalchemy import func, select

from src.services.login.models import User, Role

def default_users_if_db_empty(session):
    user_count = session.execute(
        select(func.count()).select_from(User)
    ).scalar()

    if user_count > 0:
        return

    user_data = [
        (Role.MANAGER, "Sam P.-H.", "Sammy", "Panthaleon-Hernandez","1234", "MGR001", "sammy@barflow.com"),
        (Role.EMPLOYEE, "Bruno M.", "Bruno", "Mcnicoll","1234", "EMP001", "bruno@barflow.com"),
        (Role.EMPLOYEE, "Zac B.-C.", "Zacchary", "Bedard-Chenier","1234", "EMP002", "Zacchary@barflow.com"),
        (Role.EMPLOYEE, "Jason B.", "Jason", "Bussiere","1234", "EMP003", "jason@barflow.com")
    ]
    for role, username, name, lastname, password, emp_number, email in user_data:
        user = User(
            role=role,
            _username=username,
            _name=name,
            _lastname=lastname,
            _emp_number=emp_number,
            _email=email
        )
        user.set_password(password)
        session.add(user)

    
