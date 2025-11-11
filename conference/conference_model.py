from pydantic import BaseModel


class hostInfo(BaseModel):
    name: str
    password: str
    phone: str
    email: str = None


class resetPassword(BaseModel):
    phone: str
    code: str
    new_password: str


class forgetPassword(BaseModel):
    phone: str


class modifyPassword(BaseModel):
    old_password: str = None
    new_password: str


class hostlogin(BaseModel):
    password: str = None
    phone: str = None


class Room(BaseModel):
    room_name: str
    room_position: str
    room_description: str


class reviseRoom(BaseModel):
    room_state: str
    code: str


class token(BaseModel):
    token: str


class code(BaseModel):
    code: str


class modifyRoom(BaseModel):
    code: str
    room_name: str
    room_position: str
    room_description: str


class checkUser(BaseModel):
    iphone: str


class user(BaseModel):
    phone: str
    name: str
    department: str
    gender: str


class meetInfo(BaseModel):
    time: str
    all_day: str
    room_name: str
    conference_title: str
    conference_main_content: str
    conference_people_number: str


class ReviewMeet(BaseModel):
    session_uuid: str
    status: str
    room_name: str


class inviteUserInfo(BaseModel):
    time: str
    user_phone: str
    session_uuid: str


class inviteOutUserInfo(BaseModel):
    time: str
    user_phone: str
    user_name: str
    session_uuid: str
    user_email: str = None


class ConferenceUsers(BaseModel):
    user_phone: str
    session_uuid: str
    user_email: str = None
