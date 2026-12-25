from pathlib import Path

# 1. تعديل auth.py لتسريع bcrypt إلى rounds=10
auth_path = Path("auth.py")
auth_code = auth_path.read_text(encoding="utf-8")
if "bcrypt.gensalt()" in auth_code:
    auth_code = auth_code.replace("bcrypt.gensalt()", "bcrypt.gensalt(rounds=10)")
    auth_path.write_text(auth_code, encoding="utf-8")
    print("OK: auth.py updated (bcrypt rounds=10)")
else:
    print("SKIP: bcrypt.gensalt() not found or already updated in auth.py")

# 2. تعديل main.py لإرسال الإيميل في الخلفية عبر BackgroundTasks
main_path = Path("main.py")
main_code = main_path.read_text(encoding="utf-8")

# إضافة BackgroundTasks إلى import fastapi
if "BackgroundTasks" not in main_code:
    main_code = main_code.replace(
        "from fastapi import ",
        "from fastapi import BackgroundTasks, ",
        1
    )

# إضافة background_tasks: BackgroundTasks إلى forgot_password
old_sig = """def forgot_password(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):"""
new_sig = """def forgot_password(
    payload: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):"""
if old_sig in main_code:
    main_code = main_code.replace(old_sig, new_sig, 1)

# تحويل استدعاء send_reset_email إلى مهمة خلفية
old_call = "send_reset_email(user.email, code)"
new_call = "background_tasks.add_task(send_reset_email, user.email, code)"
if old_call in main_code:
    main_code = main_code.replace(old_call, new_call, 1)

main_path.write_text(main_code, encoding="utf-8")
print("OK: main.py updated (BackgroundTasks enabled for forgot_password)")
