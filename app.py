from flask import Flask, render_template, request, redirect, url_for, session
import pandas as pd
import os
from datetime import datetime
import hashlib

app = Flask(__name__)
app.secret_key = "votre_cle_secrete_tp_inf232"  # À changer en production

# Configuration admin
ADMIN_PASSWORD = hashlib.sha256("admin123".encode()).hexdigest()  # Mot de passe: admin123

DATA_FILE = "ecoles_superieur_cameroun.csv"

# Initialiser le CSV
def init_csv():
    if not os.path.exists(DATA_FILE):
        df = pd.DataFrame(columns=[
            "ID", "Date", "Nom_Ecole", "Ville", "Departement",
            "Type_Etablissement", "Statut", "Filières_Proposées",
            "Frais_Annuel_Min", "Frais_Annuel_Max", "Qualite_Enseignement",
            "Taux_Insertion", "Possibilite_Bourse", "Site_Web", "Commentaire"
        ])
        df.to_csv(DATA_FILE, index=False)
    else:
        # Vérifier et réparer le fichier existant
        df = pd.read_csv(DATA_FILE)
        if "ID" not in df.columns:
            df.insert(0, "ID", range(1, len(df) + 1))
            df.to_csv(DATA_FILE, index=False)

def get_next_id():
    if os.path.exists(DATA_FILE):
        df = pd.read_csv(DATA_FILE)
        if len(df) == 0:
            return 1
        # Vérifier si la colonne ID existe
        if "ID" not in df.columns:
            # Ajouter la colonne ID
            df.insert(0, "ID", range(1, len(df) + 1))
            df.to_csv(DATA_FILE, index=False)
            return len(df) + 1
        return df["ID"].max() + 1
    return 1

# Routes publiques
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/submit', methods=['POST'])
def submit():
    new_id = get_next_id()
    
    nouvelle_ligne = {
        "ID": new_id,
        "Date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Nom_Ecole": request.form.get('nom_ecole'),
        "Ville": request.form.get('ville'),
        "Departement": request.form.get('departement', ''),
        "Type_Etablissement": request.form.get('type_etablissement'),
        "Statut": request.form.get('statut'),
        "Filières_Proposées": request.form.get('filieres'),
        "Frais_Annuel_Min": int(request.form.get('frais_min')) if request.form.get('frais_min') else None,
        "Frais_Annuel_Max": int(request.form.get('frais_max')) if request.form.get('frais_max') else None,
        "Qualite_Enseignement": int(request.form.get('qualite')),
        "Taux_Insertion": request.form.get('insertion'),
        "Possibilite_Bourse": request.form.get('bourse'),
        "Site_Web": request.form.get('site_web', ''),
        "Commentaire": request.form.get('commentaire', '')
    }
    
    df_existant = pd.read_csv(DATA_FILE)
    df_new = pd.DataFrame([nouvelle_ligne])
    df_final = pd.concat([df_existant, df_new], ignore_index=True)
    df_final.to_csv(DATA_FILE, index=False)
    
    return redirect(url_for('index'))

@app.route('/analyse')
def analyse():
    if os.path.exists(DATA_FILE):
        df = pd.read_csv(DATA_FILE)
        nb_reponses = len(df)
        
        if nb_reponses > 0:
            stats = {
                "nb_ecoles": nb_reponses,
                "qualite_moyenne": round(df["Qualite_Enseignement"].mean(), 2),
                "frais_moyen_min": round(df["Frais_Annuel_Min"].mean(), 0) if df["Frais_Annuel_Min"].notna().any() else 0,
                "frais_moyen_max": round(df["Frais_Annuel_Max"].mean(), 0) if df["Frais_Annuel_Max"].notna().any() else 0,
                "villes": df["Ville"].value_counts().to_dict(),
                "types": df["Type_Etablissement"].value_counts().to_dict(),
                "statuts": df["Statut"].value_counts().to_dict(),
                "qualites": df["Qualite_Enseignement"].value_counts().sort_index().to_dict(),
                "bourses": df["Possibilite_Bourse"].value_counts().to_dict(),
                "insertion": df["Taux_Insertion"].value_counts().to_dict()
            }
            # Convertir le DataFrame en HTML pour l'affichage
            table_html = df.to_html(classes='data-table', index=False)
        else:
            stats = None
            table_html = None
        
        return render_template('analyse.html', stats=stats, table_html=table_html, nb_reponses=nb_reponses)
    else:
        return render_template('analyse.html', stats=None, table_html=None, nb_reponses=0)
@app.route('/download')
def download():
    if os.path.exists(DATA_FILE):
        df = pd.read_csv(DATA_FILE)
        return df.to_csv(index=False)
    return "Aucune donnée", 404

# ============= ESPACE ADMINISTRATEUR =============

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        password = request.form.get('password')
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        if password_hash == ADMIN_PASSWORD:
            session['admin'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            return render_template('admin_login.html', error="Mot de passe incorrect")
    return render_template('admin_login.html', error=None)

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin', None)
    return redirect(url_for('index'))

@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    if os.path.exists(DATA_FILE):
        df = pd.read_csv(DATA_FILE)
        data = df.to_dict('records')
        
        if len(df) > 0:
            admin_stats = {
                "total": len(df),
                "public": len(df[df["Statut"] == "Public"]),
                "prive": len(df[df["Statut"] != "Public"]),
                "avec_bourse": len(df[df["Possibilite_Bourse"] == "Oui"]),
                "qualite_excellente": len(df[df["Qualite_Enseignement"] >= 4])
            }
        else:
            admin_stats = {"total": 0, "public": 0, "prive": 0, "avec_bourse": 0, "qualite_excellente": 0}
    else:
        data = []
        admin_stats = {"total": 0, "public": 0, "prive": 0, "avec_bourse": 0, "qualite_excellente": 0}
    
    return render_template('admin_dashboard.html', data=data, stats=admin_stats)
@app.route('/admin/edit/<int:id>', methods=['GET', 'POST'])
def admin_edit(id):
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    df = pd.read_csv(DATA_FILE)
    
    if request.method == 'POST':
        # Mettre à jour la ligne
        idx = df[df["ID"] == id].index[0]
        df.loc[idx, "Nom_Ecole"] = request.form.get('nom_ecole')
        df.loc[idx, "Ville"] = request.form.get('ville')
        df.loc[idx, "Type_Etablissement"] = request.form.get('type_etablissement')
        df.loc[idx, "Statut"] = request.form.get('statut')
        df.loc[idx, "Qualite_Enseignement"] = int(request.form.get('qualite'))
        df.to_csv(DATA_FILE, index=False)
        return redirect(url_for('admin_dashboard'))
    
    row = df[df["ID"] == id].iloc[0]
    return render_template('admin_edit.html', row=row)

@app.route('/admin/delete/<int:id>')
def admin_delete(id):
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    df = pd.read_csv(DATA_FILE)
    df = df[df["ID"] != id]
    df.to_csv(DATA_FILE, index=False)
    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    init_csv()
    app.run(debug=True)