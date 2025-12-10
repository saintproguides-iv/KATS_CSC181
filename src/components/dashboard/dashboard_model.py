from flask import Blueprint, render_template, session, redirect, url_for
import os
import psycopg2
from psycopg2.extras import RealDictCursor


def get_db_connection():
    """Establishes a connection to the PostgreSQL database."""
    return psycopg2.connect(
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT")
    )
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
        rating = ratingwhole / dividend
     
    
    return rating