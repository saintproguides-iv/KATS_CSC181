from flask import Blueprint, render_template

myswap_bp = Blueprint(
    'myswap',
    __name__,
    template_folder='../../../templates'
)

@myswap_bp.route('/')
def myswap_page():
    return render_template('myswap.html', active_page='myswap')
