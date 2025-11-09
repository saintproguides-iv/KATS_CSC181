from flask import Blueprint, render_template

profile_bp = Blueprint(
    'profile', 
    __name__,
    template_folder='../../../templates'
)

@profile_bp.route('/')
def profile_page():
    mock_user_data = {
        'name': 'Kristelle Ybanez',
        'rating': '5',
        'bio': "Hi everyone! I'm a Programmer and willing to work with you.",
        'skills': ['Programming', 'Design'],
        
        'profile_pic_filename': 'images/Profile_mock.jpg',
        'cover_photo_filename': 'images/CoverPhoto_mock.jpg'
    }

    mock_posts_data = [
        {
            'author': {'name': 'Kristelle Ybanez', 'profile_pic_filename': 'images/Profile_mock.jpg'},
            'date': 'Sept. 30, 2025',
            'status': 'Complete',
            'offer': 'I can teach you basic Programming',
            'swap_for': 'Guitar Lessons',
            'feedback': [
                {'author': 'Marcus', 'text': 'I had fun', 'rating': 5},
                {'author': 'Kristelle', 'text': 'Very worth the time', 'rating': 5}
            ]
        }
    ]

    mock_review_posts = [
        {
            'author': {'name': 'Allan Greg', 'profile_pic_filename': 'images/Profile_mock2.png'},
            'date': 'Sept. 27, 2025',
            'status': 'Completed',
            'offer': 'I can teach you basic Programming',
            'swap_for': 'Math lessons',
            'feedback': [
                {'author': 'Kristelle', 'text': 'Very worth the time', 'rating': 5},
                {'author': 'Allan', 'text': 'I had fun', 'rating': 5}
            ] 
        }
    ]
    return render_template('profile.html', active_page='profile',user=mock_user_data, posts=mock_posts_data, review_posts=mock_review_posts)