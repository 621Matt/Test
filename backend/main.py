from contextlib import asynccontextmanager
from datetime import datetime, timezone
import os

from fastapi import FastAPI, Depends, HTTPException, status, Response
from fastapi.middleware.cors import CORSMiddleware

# imports from py files
from sql.database import db_dependency
from sql.validation import (
    AccountValidation,
    CalendarObjectValidation,
    EmailVerificationRequest,
    LoginRequest,
    NotificationPreferenceUpdate,
)
from sql.database import FindUser, CreateAccount, LoginCredentials, GetProfile, CreateCalendarObject, GetCalendarObjectById, GetCalendarObjectsByUser, deleteCalendarObjectById, updateCalendarObjectById, serialize_calendar_object
from sql.database import GetCalendarObjectsByMonth
from auth import validate_token
from download import buildcsv
# from backend.eventscrapper import fetch_all_events
from eventscrapper import fetch_all_events
from notifications import (
    encrypt_webhook,
    get_or_create_preference,
    preference_response,
    process_due_notifications,
    request_email_verification,
    send_test_notification,
    utc_now,
    verify_email_token,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = None
    if os.environ.get("NOTIFICATIONS_ENABLED", "false").lower() in {"1", "true", "yes"}:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler

        scheduler = AsyncIOScheduler(timezone=timezone.utc)
        scheduler.add_job(
            process_due_notifications,
            "interval",
            minutes=1,
            id="daily-notification-dispatch",
            max_instances=1,
            coalesce=True,
            misfire_grace_time=60,
            next_run_time=datetime.now(timezone.utc),
        )
        scheduler.start()
    try:
        yield
    finally:
        if scheduler is not None:
            scheduler.shutdown(wait=False)


app = FastAPI(lifespan=lifespan)

# Without this, the browser blocks every fetch() call from the frontend
# (different port = different origin) even though the request itself
# would succeed. Only the dev server origins are allowlisted for now.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post('/create_account', status_code=status.HTTP_201_CREATED)
async def CreateAccountHandler(user: AccountValidation, db: db_dependency):
    return CreateAccount(user, db)

@app.get('/users/{username}', status_code=status.HTTP_200_OK)
async def FindUserHandler(username: str, db: db_dependency):
    return FindUser(username, db)

@app.get('/profile/me', status_code=status.HTTP_200_OK)
async def GetMyProfileHandler(db: db_dependency, payload: dict = Depends(validate_token)):
    username = payload.get('sub')
    return GetProfile(username, db, payload)

@app.get('/profile/{username}', status_code=status.HTTP_200_OK)
async def GetProfileHandler(username: str, db: db_dependency, payload: dict = Depends(validate_token)):
    return GetProfile(username, db, payload)
    
@app.post('/login', status_code=status.HTTP_200_OK)
async def LoginCredentialsHandler(credentials: LoginRequest, db: db_dependency):
    return LoginCredentials(credentials.username, credentials.password, db)

@app.post('/calendar', status_code=status.HTTP_201_CREATED)
async def CreateCalendarObjectHandler(item: CalendarObjectValidation, db: db_dependency,payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    return CreateCalendarObject(owner.id, item, db)

@app.get('/calendar', status_code=status.HTTP_200_OK)
async def GetCalendarObjectsByUserHandler(db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    return [serialize_calendar_object(item) for item in GetCalendarObjectsByUser(owner.id, db)]

@app.get('/calendar/export', status_code=status.HTTP_200_OK)
async def GetMyCalendarObjectsByMonthHandler(db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    calendarObjects = GetCalendarObjectsByMonth(owner.id, db)
    csvData = buildcsv(calendarObjects)
    return Response(content=csvData, media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="Calendar.csv"'})

@app.get('/calendar/{object_id}', status_code=status.HTTP_200_OK)
async def GetCalendarObjectByIdHandler(object_id: int, db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    calendar_object = GetCalendarObjectById(object_id, db)
    
    if calendar_object.owner_id != owner.id:
        raise HTTPException(status_code=403, detail="Access denied!")
    return serialize_calendar_object(calendar_object)

@app.get('/api/events', status_code=status.HTTP_200_OK)
async def GetEvents():
    events = fetch_all_events()
    return {"events" : events}

@app.put('/calendar/{object_id}', status_code=status.HTTP_200_OK)
async def updateCalendarObjectByIdHandler(object_id: int, item: CalendarObjectValidation, db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    return updateCalendarObjectById(owner.id, object_id, item, db)

@app.delete('/calendar/{object_id}', status_code=status.HTTP_204_NO_CONTENT)
async def deleteCalendarObjectByIdHandler(object_id: int, db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    deleteCalendarObjectById(owner.id, object_id, db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get('/notifications/preferences', status_code=status.HTTP_200_OK)
async def GetNotificationPreferencesHandler(db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    return preference_response(get_or_create_preference(db, owner.id))


@app.put('/notifications/preferences', status_code=status.HTTP_200_OK)
async def UpdateNotificationPreferencesHandler(
    item: NotificationPreferenceUpdate,
    db: db_dependency,
    payload: dict = Depends(validate_token),
):
    owner = FindUser(payload.get('sub'), db)
    preference = get_or_create_preference(db, owner.id)

    if item.email_enabled and preference.email_verified_at is None:
        raise HTTPException(status_code=409, detail="Verify your email before enabling email notifications")

    if item.clear_discord_webhook:
        preference.discord_webhook_encrypted = None
    if item.discord_webhook_url:
        preference.discord_webhook_encrypted = encrypt_webhook(item.discord_webhook_url)
    if item.discord_enabled and not preference.discord_webhook_encrypted:
        raise HTTPException(status_code=409, detail="Add a Discord webhook before enabling Discord notifications")

    preference.email_enabled = item.email_enabled
    preference.discord_enabled = item.discord_enabled
    preference.digest_time = item.digest_time
    preference.timezone = item.timezone
    preference.updated_at = utc_now()
    db.commit()
    db.refresh(preference)
    return preference_response(preference)


@app.post('/notifications/email/verification', status_code=status.HTTP_202_ACCEPTED)
async def RequestEmailVerificationHandler(db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    preference = get_or_create_preference(db, owner.id)
    if preference.email_verified_at is not None:
        return {"message": "Email is already verified"}
    try:
        request_email_verification(db, owner)
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(status_code=503, detail="Verification email could not be sent") from error
    return {"message": "Verification email sent"}


@app.post('/notifications/email/verify', status_code=status.HTTP_200_OK)
async def VerifyEmailHandler(item: EmailVerificationRequest, db: db_dependency):
    verify_email_token(db, item.token)
    return {"message": "Email verified"}


@app.post('/notifications/test/{channel}', status_code=status.HTTP_200_OK)
async def TestNotificationHandler(
    channel: str,
    db: db_dependency,
    payload: dict = Depends(validate_token),
):
    owner = FindUser(payload.get('sub'), db)
    preference = get_or_create_preference(db, owner.id)
    try:
        send_test_notification(db, owner, preference, channel)
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(status_code=502, detail=f"{channel.capitalize()} test could not be sent") from error
    return {"message": f"{channel.capitalize()} test sent"}
