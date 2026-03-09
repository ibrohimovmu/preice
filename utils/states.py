from aiogram.fsm.state import State, StatesGroup

class SMMState(StatesGroup):
    category = State()
    service = State()
    link = State()
    quantity = State()
    confirm = State()

class VirtualNumberState(StatesGroup):
    country = State()
    confirm = State()
    waiting_sms = State()

class DepositState(StatesGroup):
    amount = State()
    confirm = State()

class PUBGState(StatesGroup):
    player_id = State()
    zone_id = State()
    confirm = State()

class AdminState(StatesGroup):
    broadcast = State()

class WhiteLabelState(StatesGroup):
    wait_token = State()

class TeacherRegState(StatesGroup):
    fullname = State()
    subject = State()
    experience = State()
