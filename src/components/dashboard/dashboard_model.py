from flask import Blueprint, render_template, session, redirect, url_for
import os
from config import get_db_connection
import psycopg2
from psycopg2.extras import RealDictCursor


def get_rating():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('''select TRIM_SCALE(AVG(rate)) as full_rating1
                  FROM ratings
                  WHERE secondrater  = %s ''', ([session["user_id"]]))
    rating1 = cur.fetchone()[0]
    cur.execute('''select TRIM_SCALE(AVG(rate2)) as full_rating2
                  FROM ratings
                  WHERE firstrater = %s ''', ([session["user_id"]]))
    rating2 = cur.fetchone()[0]
    if rating1 is None:
        rating1 = 0 
        dividend = 1
        rating = rating2
    elif rating2 is None: 
        rating2 = 0 
        dividend = 1
        rating = rating1
    else: 
        dividend = 2
        ratingwhole = (rating1 + rating2)
        rating = round(ratingwhole / dividend, 2)
     
    
    return rating