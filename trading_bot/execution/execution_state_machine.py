class ExecutionStateMachine:

    def __init__(self):
        self.state = "IDLE"

    def prepare(self):
        self.state = "READY"
        return self.state

    def entry_submitted(self):
        self.state = "ENTRY_SUBMITTED"
        return self.state

    def entry_failed(self):
        self.state = "ENTRY_FAILED"
        return self.state

    def fill_confirmed(self):
        self.state = "FILL_CONFIRMED"
        return self.state

    def position_confirmed(self):
        self.state = "POSITION_CONFIRMED"
        return self.state

    def position_failed(self):
        self.state = "POSITION_MISMATCH"
        return self.state

    def protection_submitted(self):
        self.state = "PROTECTION_SUBMITTED"
        return self.state

    def protection_failed(self):
        self.state = "PROTECTION_FAILED"
        return self.state

    def protection_verified(self):
        self.state = "MANAGING_POSITION"
        return self.state

    def protection_verification_failed(self):
        self.state = "PROTECTION_VERIFICATION_FAILED"
        return self.state