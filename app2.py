
import streamlit as st
import mysql.connector
import sqlite3
import pandas as pd
from datetime import date

# Page configuration
st.set_page_config(
    page_title="Earthquake Management System",
    layout="wide"
)

st.title("Earthquake Management System")
st.write("Manage earthquake records using SQLite and MySQL")

# Database selection
st.sidebar.title("Database Selection")

database=st.sidebar.selectbox(
    "Select Database",
    ["MySQL","SQLite"]
)

# Database connection
def get_connection():

    if database=="MySQL":
        conn=mysql.connector.connect(
            host="localhost",
            user="root",
            password="melden",
            database="earthquake_db"
        )

    else:
        conn=sqlite3.connect("earthquake.db")
        conn.execute("PRAGMA foreign_keys=ON")

    return conn


#Convert query placeholders according to database
def prepare_query(query):

    if database=="SQLite":
        query=query.replace("%s","?")

    return query


#Create SQLite tables 
def create_sqlite_tables():

    conn=sqlite3.connect("earthquake.db")
    cursor=conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS locations (
        location_id INTEGER PRIMARY KEY,
        city TEXT,
        country TEXT,
        latitude REAL,
        longitude REAL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS earthquakes (
        earthquake_id INTEGER PRIMARY KEY,
        location_id INTEGER,
        magnitude REAL,
        depth REAL,
        date DATE,
        damage_level TEXT,
        FOREIGN KEY (location_id)
        REFERENCES locations(location_id)
    )
    """)

    conn.commit()
    cursor.close()
    conn.close()


create_sqlite_tables()


#Test database connection
try:
    conn=get_connection()
    st.success(f"Connected to {database} successfully")
    conn.close()

except Exception as err:
    st.error(f"Database connection failed: {err}")


#Sidebar navigation
st.sidebar.title("Navigation")

menu=st.sidebar.selectbox(
    "Select an operation",
    ["Create","Read","Update","Delete"]
)

st.subheader(menu + " Records")


#create records
if menu=="Create":

    st.subheader("Add New Location")

    with st.form("location_form"):

        location_id=st.number_input("Location ID",min_value=1,step=1)
        city=st.text_input("City")
        country=st.text_input("Country")
        latitude=st.number_input("Latitude",format="%.6f")
        longitude=st.number_input("Longitude",format="%.6f")

        submit=st.form_submit_button("Add Location")

        if submit:
            if city.strip()=="" or country.strip()=="":
                st.warning("Please enter all required details")

            else:
                try:
                    conn=get_connection()
                    cursor=conn.cursor()

                    query="""
                    INSERT INTO locations
                    (location_id,city,country,latitude,longitude)
                    VALUES (%s,%s,%s,%s,%s)
                    """

                    values=(location_id,city,country,latitude,longitude)

                    cursor.execute(prepare_query(query),values)
                    conn.commit()

                    st.success("Location added successfully")

                    cursor.close()
                    conn.close()

                except Exception as err:
                    conn.rollback()
                    st.error(f"Error: {err}")
                    conn.close()

    st.divider()

    st.subheader("Add New Earthquake")

    with st.form("earthquake_form"):

        earthquake_id=st.number_input("Earthquake ID",min_value=1,step=1)
        location_id=st.number_input("Location ID",min_value=1,step=1)
        magnitude=st.number_input("Magnitude",min_value=0.0,step=0.1)
        depth=st.number_input("Depth (km)",min_value=0.0,step=1.0)

        date_value=st.date_input(
            "Date",
            min_value=date(1900,1,1),
            max_value=date.today()
        )

        damage_level=st.selectbox(
            "Damage Level",
            ["Low","Moderate","High","Severe"]
        )

        submit=st.form_submit_button("Add Earthquake")

        if submit:
            try:
                conn=get_connection()
                cursor=conn.cursor()

                query="""
                INSERT INTO earthquakes
                (earthquake_id,location_id,magnitude,depth,date,damage_level)
                VALUES (%s,%s,%s,%s,%s,%s)
                """

                if database=="SQLite":
                    date_value=str(date_value)

                values=(
                    earthquake_id,location_id,magnitude,
                    depth,date_value,damage_level
                )

                cursor.execute(prepare_query(query),values)
                conn.commit()

                st.success("Earthquake record added successfully")

                cursor.close()
                conn.close()

            except Exception as err:
                conn.rollback()
                st.error(f"Error: {err}")
                conn.close()


#read records
elif menu=="Read":

    st.divider()

    st.subheader("All Location Records")

    try:
        conn=get_connection()

        query="SELECT * FROM locations"

        df=pd.read_sql_query(query,conn)

        if not df.empty:
            st.dataframe(df,use_container_width=True)
        else:
            st.info("No location records found.")

        conn.close()

    except Exception as err:
        st.error(f"Error: {err}")


    st.subheader("All Earthquake Records")

    try:
        conn=get_connection()

        query="""
        SELECT e.earthquake_id,l.city,l.country,
               e.magnitude,e.depth,e.date,e.damage_level
        FROM earthquakes e
        INNER JOIN locations l
        ON e.location_id=l.location_id
        """

        df=pd.read_sql_query(query,conn)

        if not df.empty:
            st.dataframe(df,use_container_width=True)
        else:
            st.info("No earthquake records found")

        conn.close()

    except Exception as err:
        st.error(f"Error: {err}")


    st.subheader("Search Earthquakes")

    search_country=st.text_input("Search by Country")

    min_magnitude=st.number_input(
        "Minimum Magnitude",
        min_value=0.0,
        step=0.1
    )

    if st.button("Search"):

        try:
            conn=get_connection()
            cursor=conn.cursor()

            query="""
            SELECT e.earthquake_id,l.city,l.country,
                   e.magnitude,e.depth,e.date,e.damage_level
            FROM earthquakes e
            INNER JOIN locations l
            ON e.location_id=l.location_id
            WHERE l.country LIKE %s AND e.magnitude >= %s
            """

            values=("%"+search_country+"%",min_magnitude)

            cursor.execute(prepare_query(query),values)
            records=cursor.fetchall()

            if records:
                df=pd.DataFrame(records,columns=[
                    "Earthquake ID","City","Country",
                    "Magnitude","Depth","Date","Damage Level"
                ])

                st.dataframe(df,use_container_width=True)

            else:
                st.info("No matching earthquake records found.")

            cursor.close()
            conn.close()

        except Exception as err:
            st.error(f"Error: {err}")


#update records
elif menu=="Update":

    st.subheader("Update Earthquake Record")

    earthquake_id=st.number_input(
        "Enter Earthquake ID",
        min_value=1,
        step=1
    )

    record_key="record_"+database

    if st.button("Find Record"):

        try:
            conn=get_connection()
            cursor=conn.cursor()

            query="SELECT * FROM earthquakes WHERE earthquake_id=%s"

            cursor.execute(prepare_query(query),(earthquake_id,))

            record=cursor.fetchone()

            if record:
                st.session_state[record_key]=record
                st.success("Record found")

            else:
                st.session_state.pop(record_key,None)
                st.error("Earthquake ID not found")

            cursor.close()
            conn.close()

        except Exception as err:
            st.error(f"Error: {err}")


    if record_key in st.session_state:

        record=st.session_state[record_key]

        with st.form("update_form"):

            location_id=st.number_input(
                "Location ID",
                value=int(record[1]),
                min_value=1
            )

            magnitude=st.number_input(
                "Magnitude",
                value=float(record[2])
            )

            depth=st.number_input(
                "Depth",
                value=float(record[3])
            )

            damage_level=st.selectbox(
                "Damage Level",
                ["Low","Moderate","High","Severe"],
                index=["Low","Moderate","High","Severe"].index(record[5])
                if record[5] in ["Low","Moderate","High","Severe"] else 0
            )

            submit=st.form_submit_button("Update Record")

            if submit:

                try:
                    conn=get_connection()
                    cursor=conn.cursor()

                    query="""
                    UPDATE earthquakes
                    SET location_id=%s,magnitude=%s,
                        depth=%s,damage_level=%s
                    WHERE earthquake_id=%s
                    """

                    values=(
                        location_id,magnitude,depth,
                        damage_level,earthquake_id
                    )

                    cursor.execute(prepare_query(query),values)
                    conn.commit()

                    st.success("Record updated successfully")

                    cursor.close()
                    conn.close()

                    del st.session_state[record_key]

                except Exception as err:
                    conn.rollback()
                    st.error(f"Error: {err}")
                    conn.close()


#delete records
elif menu=="Delete":

    st.subheader("Delete Earthquake Record")

    earthquake_id=st.number_input(
        "Enter Earthquake ID to Delete",
        min_value=1,
        step=1
    )

    confirm=st.checkbox("I confirm that I want to delete this record")

    if st.button("Delete Record"):

        if confirm:

            try:
                conn=get_connection()
                cursor=conn.cursor()

                query="DELETE FROM earthquakes WHERE earthquake_id=%s"

                cursor.execute(prepare_query(query),(earthquake_id,))

                if cursor.rowcount>0:
                    conn.commit()
                    st.success("Earthquake record deleted successfully")

                else:
                    conn.rollback()
                    st.error("Earthquake ID not found.")

                cursor.close()
                conn.close()

            except Exception as err:
                conn.rollback()
                st.error(f"Error: {err}")
                conn.close()

        else:
            st.warning("Please confirm before deleting the record")
