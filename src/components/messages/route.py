from flask import Blueprint, render_template

messages_bp = Blueprint(
    'messages',
    __name__,
    template_folder='../../../templates'
)

@messages_bp.route('/')
def messages_page():
    return render_template('messages.html', active_page='messages')
