import pam

def authenticate(username, password):
    return pam.pam().authenticate(username, password)
