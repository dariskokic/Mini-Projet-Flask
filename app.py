from flask import Flask, request, render_template, redirect, flash, session, g
import pymysql.cursors

app = Flask(__name__)
app.secret_key = 'une cle(token) : grain de sel(any random string)'


def get_db():
    if 'db' not in g:
        g.db = pymysql.connect(
            host="serveurmysql.iut-bm.univ-fcomte.fr",
            user="dkokic",
            password="secret",
            database="BDD_dkokic",
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )

    return g.db


@app.teardown_appcontext
def teardown_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()

# ============== Page d'Accueil ============== #

@app.route('/', methods=['GET'])
def show_index():
    mycursor = get_db().cursor()
    animateurs_sql = '''
    SELECT COUNT(id_salle) AS nbSalles
    FROM salle_cours;
    '''

    animations_sql = '''
    SELECT COUNT(id_type_salle) AS nbTypes
    FROM type_salle;
    '''
    mycursor.execute(animateurs_sql)
    nbSalles = mycursor.fetchone()['nbSalles']
    mycursor.execute(animations_sql)
    nbTypes = mycursor.fetchone()['nbTypes']

    return render_template('index.html', nbSalles=nbSalles, nbTypes=nbTypes)


# ========== Filtre des Salles de Cours (session) ========== #

@app.route('/salle-cours/filtre', methods=['GET'])
def show_salle_cours_filtre():
    print('''affichage de l'interface avec filtre sur les salles de cours''')
    mycursor = get_db().cursor()

    # Les types de salles, affichés sous forme de checkbox
    sql = '''
    SELECT id_type_salle, nom_type_salle
    FROM type_salle
    ORDER BY nom_type_salle;
    '''
    mycursor.execute(sql)
    items_filtre = mycursor.fetchall()

    # Les salles, affichées sous forme de cards
    sql = '''
    SELECT salle_cours.id_salle, salle_cours.nom_salle, salle_cours.nb_max_etudiants, salle_cours.nb_machines,
           salle_cours.nb_prises_courant, salle_cours.surface, salle_cours.batiment, salle_cours.etage,
           salle_cours.photo, type_salle.nom_type_salle
    FROM salle_cours
    JOIN type_salle ON salle_cours.type_salle_id = type_salle.id_type_salle
    '''
    conditions = []
    list_param = []
    # Les 'if' suivants sont nécessaires : chaque filtre n'est appliqué que s'il est en session
    if 'filter_word' in session:
        conditions.append('salle_cours.nom_salle LIKE %s')
        list_param.append('%' + session['filter_word'] + '%')
    if 'filter_etudiants_min' in session:
        conditions.append('salle_cours.nb_max_etudiants BETWEEN %s AND %s')
        list_param.append(session['filter_etudiants_min'])
        list_param.append(session['filter_etudiants_max'])
    if 'filter_machines_min' in session:
        conditions.append('salle_cours.nb_machines BETWEEN %s AND %s')
        list_param.append(session['filter_machines_min'])
        list_param.append(session['filter_machines_max'])
    if 'filter_prises_min' in session:
        conditions.append('salle_cours.nb_prises_courant BETWEEN %s AND %s')
        list_param.append(session['filter_prises_min'])
        list_param.append(session['filter_prises_max'])
    if 'filter_surface_min' in session:
        conditions.append('salle_cours.surface BETWEEN %s AND %s')
        list_param.append(session['filter_surface_min'])
        list_param.append(session['filter_surface_max'])
    if 'filter_types' in session:
        conditions.append('salle_cours.type_salle_id IN %s')
        list_param.append(tuple(session['filter_types']))
    if conditions:  # sans condition, pas de WHERE : on garde toutes les salles
        sql = sql + ' WHERE ' + ' AND '.join(conditions)
    sql = sql + ' ORDER BY salle_cours.nom_salle;'
    mycursor.execute(sql, tuple(list_param))
    salles_cours = mycursor.fetchall()

    return render_template('salle_cours/filtre_salle_cours.html',
                           items_filtre=items_filtre, salles_cours=salles_cours)


@app.route('/salle-cours/filtre', methods=['POST'])
def valid_salle_cours_filtre():
    print('''mise en session du filtre sur les salles de cours''')
    filter_word = request.form.get('filter_word', '')
    filter_types = request.form.getlist('filter_types')
    filter_etudiants_min = request.form.get('filter_etudiants_min', '')
    filter_etudiants_max = request.form.get('filter_etudiants_max', '')
    filter_machines_min = request.form.get('filter_machines_min', '')
    filter_machines_max = request.form.get('filter_machines_max', '')
    filter_prises_min = request.form.get('filter_prises_min', '')
    filter_prises_max = request.form.get('filter_prises_max', '')
    filter_surface_min = request.form.get('filter_surface_min', '')
    filter_surface_max = request.form.get('filter_surface_max', '')

    # On repart de zéro : un champ vidé ou une case décochée enlève son filtre
    session.pop('filter_word', None)
    session.pop('filter_types', None)
    session.pop('filter_etudiants_min', None)
    session.pop('filter_etudiants_max', None)
    session.pop('filter_machines_min', None)
    session.pop('filter_machines_max', None)
    session.pop('filter_prises_min', None)
    session.pop('filter_prises_max', None)
    session.pop('filter_surface_min', None)
    session.pop('filter_surface_max', None)

    # Les 'if' suivants sont nécessaires : on ne garde en session que les filtres valides et remplis
    if filter_word:
        session['filter_word'] = filter_word
    if filter_types:
        session['filter_types'] = filter_types

    if filter_etudiants_min or filter_etudiants_max:
        if filter_etudiants_min.isdecimal() and filter_etudiants_max.isdecimal():
            if int(filter_etudiants_min) <= int(filter_etudiants_max):
                session['filter_etudiants_min'] = filter_etudiants_min
                session['filter_etudiants_max'] = filter_etudiants_max
            else:
                flash(u'Étudiants : le min doit être inférieur ou égal au max')
        else:
            flash(u'Étudiants : min et max doivent être des nombres entiers')

    if filter_machines_min or filter_machines_max:
        if filter_machines_min.isdecimal() and filter_machines_max.isdecimal():
            if int(filter_machines_min) <= int(filter_machines_max):
                session['filter_machines_min'] = filter_machines_min
                session['filter_machines_max'] = filter_machines_max
            else:
                flash(u'Machines : le min doit être inférieur ou égal au max')
        else:
            flash(u'Machines : min et max doivent être des nombres entiers')

    if filter_prises_min or filter_prises_max:
        if filter_prises_min.isdecimal() and filter_prises_max.isdecimal():
            if int(filter_prises_min) <= int(filter_prises_max):
                session['filter_prises_min'] = filter_prises_min
                session['filter_prises_max'] = filter_prises_max
            else:
                flash(u'Prises : le min doit être inférieur ou égal au max')
        else:
            flash(u'Prises : min et max doivent être des nombres entiers')

    if filter_surface_min or filter_surface_max:
        if filter_surface_min.isdecimal() and filter_surface_max.isdecimal():
            if int(filter_surface_min) <= int(filter_surface_max):
                session['filter_surface_min'] = filter_surface_min
                session['filter_surface_max'] = filter_surface_max
            else:
                flash(u'Surface : le min doit être inférieur ou égal au max')
        else:
            flash(u'Surface : min et max doivent être des nombres entiers')

    return redirect('/salle-cours/filtre')


@app.route('/salle-cours/filtre/suppr', methods=['POST'])
def delete_salle_cours_filtre():
    print('''suppression du filtre en session''')
    session.pop('filter_word', None)
    session.pop('filter_types', None)
    session.pop('filter_etudiants_min', None)
    session.pop('filter_etudiants_max', None)
    session.pop('filter_machines_min', None)
    session.pop('filter_machines_max', None)
    session.pop('filter_prises_min', None)
    session.pop('filter_prises_max', None)
    session.pop('filter_surface_min', None)
    session.pop('filter_surface_max', None)
    return redirect('/salle-cours/filtre')

# ============== Page Etat Global ============== #

@app.route('/etat-global', methods=['GET'])
def etat_global():
    print('''affichage du formulaire pour voir la page sur l'etat global''')
    mycursor = get_db().cursor()

    sql = '''
    SELECT COUNT(id_salle) AS nb_salles, SUM(nb_max_etudiants) AS nb_etudiants_total,
        SUM(nb_machines) AS nb_machines_total, SUM(nb_prises_courant) AS nb_prises_total,
        ROUND(AVG(surface)) AS surface_moyenne
    FROM salle_cours;
    '''
    mycursor.execute(sql)
    stats = mycursor.fetchone()

    sql = '''
    SELECT type_salle.id_type_salle, type_salle.nom_type_salle, type_salle.type_cours,
        COUNT(salle_cours.id_salle) AS nb_salles, SUM(salle_cours.nb_max_etudiants) AS nb_etudiants_total,
        SUM(salle_cours.nb_machines) AS nb_machines_total, SUM(salle_cours.nb_prises_courant) AS nb_prises_total,
        ROUND(AVG(salle_cours.surface)) AS surface_moyenne
    FROM type_salle
    LEFT JOIN salle_cours ON type_salle.id_type_salle = salle_cours.type_salle_id
    GROUP BY type_salle.id_type_salle, type_salle.nom_type_salle, type_salle.type_cours
    ORDER BY type_salle.id_type_salle;
    '''
    mycursor.execute(sql)
    types_salles = mycursor.fetchall()

    return render_template('etat_global.html', stats=stats, types_salles=types_salles)


# ========== Salles de Cours ========== #

@app.route('/salle-cours/show', methods=['GET'])
def show_salle_cours():
    print('''affichage du formulaire pour voir la page sur les salles de cours''')
    mycursor = get_db().cursor()

    sql = ''' 
    SELECT salle_cours.id_salle, salle_cours.nom_salle, salle_cours.type_salle_id, type_salle.nom_type_salle,
           type_salle.type_cours, salle_cours.surface,salle_cours.nb_max_etudiants, salle_cours.nb_machines, 
           salle_cours.nb_prises_courant, salle_cours.batiment, salle_cours.etage,salle_cours.photo
    FROM salle_cours
    JOIN type_salle ON salle_cours.type_salle_id = type_salle.id_type_salle
    ORDER BY salle_cours.id_salle
    '''
    mycursor.execute(sql)
    salles_cours = mycursor.fetchall()

    return render_template('salle_cours/show_salle_cours.html', salles_cours=salles_cours)

@app.route('/salle-cours/etat')
def etat_salle_cours():
    print('''affichage du formulaire pour voir l'état d'une salle de cours''')
    mycursor = get_db().cursor()
    id = request.args.get('id')

    sql = '''
    SELECT *
    FROM salle_cours
    WHERE id_salle = %s;
    '''
    mycursor.execute(sql, (id,))
    salle_cours = mycursor.fetchone()

    sql = '''
    SELECT *
    FROM type_salle
    JOIN salle_cours on type_salle.id_type_salle = type_salle_id
    WHERE salle_cours.id_salle = %s;
    '''
    mycursor.execute(sql, (id,))
    type_salle = mycursor.fetchone()

    sql = '''
    SELECT nb_max_etudiants / nb_machines as ratio_etudiants_machines,
        nb_max_etudiants / nb_prises_courant as ratio_etudiants_prises,
        nb_max_etudiants / surface as ratio_etudiants_surface
    FROM salle_cours
    WHERE id_salle = %s;
    '''
    mycursor.execute(sql, (id,))
    stats = mycursor.fetchone()

    return render_template('salle_cours/etat_salle_cours.html', salle_cours=salle_cours, type_salle=type_salle, stats=stats)


@app.route('/salle-cours/add', methods=['GET'])
def add_salle_cours():
    print('''affichage du formulaire pour ajouter une salle de cours''')
    mycursor = get_db().cursor()

    sql = '''
    SELECT DISTINCT batiment
    FROM salle_cours
    ORDER BY batiment;
    '''
    mycursor.execute(sql)

    liste_batiment = mycursor.fetchall()

    sql = '''
    SELECT DISTINCT photo
    FROM salle_cours
    ORDER BY photo;
    '''
    mycursor.execute(sql)
    liste_photo = mycursor.fetchall()

    sql = '''
    SELECT id_type_salle, nom_type_salle
    FROM type_salle
    ORDER BY id_type_salle;
    '''
    mycursor.execute(sql)
    liste_type = mycursor.fetchall()

    return render_template('salle_cours/add_salle_cours.html',
                           liste_batiment=liste_batiment, liste_photo=liste_photo, liste_type=liste_type)

@app.route('/salle-cours/add', methods=['POST'])
def valid_add_salle_cours():
    print('''ajout d'une salle de cours''')
    mycursor = get_db().cursor()

    # Récupération de toutes les valeurs entrées dans le ADD
    nom_salle = request.form.get('nom_salle')
    surface = request.form.get('surface', 0)
    nb_max_etudiants = request.form.get('nb_max_etudiants', 0)
    nb_machines = request.form.get('nb_machines', 0)
    nb_prises_courant = request.form.get('nb_prises_courant', 0)
    etage = request.form.get("etage", 'NULL')
    batiment = request.form.get('batiment', 0)
    type_salle_id = request.form.get('type_salle_id', 0)
    photo = request.form.get('photo')

    options = (nom_salle, etage, nb_max_etudiants, surface,nb_prises_courant,
               nb_machines, batiment, type_salle_id, photo)
    sql = '''
    INSERT INTO salle_cours (id_salle, nom_salle, etage, nb_max_etudiants, surface, nb_prises_courant, nb_machines, batiment, type_salle_id, photo)
    VALUES (NULL, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    '''

    mycursor.execute(sql, options)
    get_db().commit()

    return redirect('/salle-cours/show')

@app.route('/salle-cours/edit', methods=['GET'])
def edit_salle_cours():
    print('''affichage du formulaire pour modifier une salle de cours''')
    mycursor = get_db().cursor()
    id = request.args.get('id')

    sql = '''
    SELECT *
    FROM salle_cours
    WHERE id_salle=%s;
    '''
    mycursor.execute(sql, (id,))
    salle_cours = mycursor.fetchone()

    sql = '''
    SELECT *
    FROM type_salle
    JOIN salle_cours ON type_salle.id_type_salle = salle_cours.type_salle_id
    WHERE salle_cours.id_salle = %s;
    '''
    mycursor.execute(sql, (id,))
    type_salle = mycursor.fetchone()

    # ===== Le SQL nécessaire seulement pour les listes déroulantes ===== #
    sql = '''
    SELECT DISTINCT batiment
    FROM salle_cours
    ORDER BY batiment;
    '''
    mycursor.execute(sql)

    liste_batiment = mycursor.fetchall()

    sql = '''
    SELECT DISTINCT photo
    FROM salle_cours
    ORDER BY photo;
    '''
    mycursor.execute(sql)
    liste_photo = mycursor.fetchall()

    sql = '''
    SELECT id_type_salle, nom_type_salle
    FROM type_salle
    ORDER BY id_type_salle;
    '''
    mycursor.execute(sql)
    liste_type = mycursor.fetchall()

    return render_template('salle_cours/edit_salle_cours.html',salle_cours=salle_cours,
                           type_salle=type_salle, liste_batiment=liste_batiment, liste_photo=liste_photo,
                           liste_type=liste_type)

@app.route('/salle-cours/edit', methods=['POST'])
def valid_edit_salle_cours():
    print('''modification du participant''')
    mycursor = get_db().cursor()
    id = request.form.get('id')

    # Récupération de toutes les valeurs entrées dans le EDIT
    nom_salle = request.form.get('nom_salle')
    surface = request.form.get('surface')
    nb_max_etudiants = request.form.get('nb_max_etudiants')
    nb_machines = request.form.get('nb_machines')
    nb_prises_courant = request.form.get('nb_prises_courant')
    etage = request.form.get("etage")
    batiment = request.form.get('batiment', 'NULL')
    type_salle_id = request.form.get('type_salle_id')
    photo = request.form.get('photo')

    options = (nom_salle, surface, nb_max_etudiants, nb_machines, nb_prises_courant,
               etage, batiment, type_salle_id, photo, id)
    sql = '''
    UPDATE salle_cours
    SET nom_salle = %s, surface = %s, nb_max_etudiants = %s, nb_machines = %s, nb_prises_courant = %s,
        etage = %s, batiment = %s, type_salle_id = %s, photo = %s
    WHERE id_salle=%s;
    '''
    mycursor.execute(sql, options)
    get_db().commit()

    return redirect('/salle-cours/show')

@app.route('/salle-cours/delete')
def delete_salle_cours():
    print('''suppression d'une salle de cours''')
    id = request.args.get('id', 0)
    mycursor = get_db().cursor()
    sql = ''' DELETE FROM salle_cours WHERE id_salle=%s; '''
    mycursor.execute(sql, (id,))
    get_db().commit()
    return redirect('/salle-cours/show')


# ========== Type de Salles ========== #

@app.route('/type-salle/show', methods=['GET'])
def show_type_salle():
    print('''affichage du formulaire voir la page sur les participants''')
    mycursor = get_db().cursor()

    sql = ''' 
    SELECT type_salle.id_type_salle, type_salle.nom_type_salle, type_salle.type_cours,
           COUNT(salle_cours.id_salle) AS nb_salles
    FROM type_salle
    LEFT JOIN salle_cours ON type_salle.id_type_salle = salle_cours.type_salle_id
    GROUP BY type_salle.id_type_salle, type_salle.nom_type_salle, type_salle.type_cours
    ORDER BY id_type_salle
    '''
    mycursor.execute(sql)
    types_salles = mycursor.fetchall()

    return render_template('type_salle/show_type_salle.html', types_salles=types_salles)

@app.route('/type-salle/etat')
def etat_type_salle():
    print('''affichage du formulaire pour voir l'état d'un type de salle''')
    mycursor = get_db().cursor()
    id = request.args.get('id')

    sql = '''
    SELECT *
    FROM type_salle
    WHERE id_type_salle = %s;
    '''
    mycursor.execute(sql, (id,))
    type_salle = mycursor.fetchone()

    sql = '''
    SELECT *
    FROM salle_cours
    JOIN type_salle on type_salle_id = type_salle.id_type_salle
    WHERE type_salle.id_type_salle = %s;
    '''
    mycursor.execute(sql, (id,))
    salle_cours = mycursor.fetchall()

    sql = '''
    SELECT COUNT(id_salle) as nb_salle, SUM(nb_max_etudiants) as nb_etudiants_total,
        SUM(nb_prises_courant) as nb_prises_total, SUM(nb_machines) as nb_machines_total,
        ROUND(AVG(nb_max_etudiants)) as moyenne_etudiants, ROUND(AVG(nb_prises_courant)) as moyenne_prises, 
        ROUND(AVG(nb_machines)) as moyenne_machines
    FROM salle_cours
    JOIN type_salle on salle_cours.type_salle_id = id_type_salle
    WHERE id_type_salle = %s;
    '''
    mycursor.execute(sql, (id,))
    stats = mycursor.fetchone()

    return render_template('type_salle/etat_type_salle.html', type_salle=type_salle,
                           salle_cours=salle_cours, stats=stats)


@app.route('/type-salle/add', methods=['GET'])
def add_type_salle():
    print('''affichage du formulaire pour ajouter une salle de cours''')
    return render_template('type_salle/add_type_salle.html')

@app.route('/type-salle/add', methods=['POST'])
def valid_add_type_salle():
    print('''ajout d'une salle de cours''')
    mycursor = get_db().cursor()

    # Récupération de toutes les valeurs entrées dans le ADD
    nom_type_salle = request.form.get('nom_type_salle')
    type_cours = request.form.get('type_cours')

    options = (nom_type_salle, type_cours)
    sql = '''
    INSERT INTO type_salle (id_type_salle, nom_type_salle, type_cours)
    VALUES (NULL, %s, %s)
    '''

    mycursor.execute(sql, options)
    get_db().commit()

    return redirect('/type-salle/show')

@app.route('/type-salle/edit', methods=['GET'])
def edit_type_salle():
    print('''affichage du formulaire pour modifier un type de salle''')
    mycursor = get_db().cursor()
    id = request.args.get('id')

    sql = '''
    SELECT *
    FROM type_salle
    WHERE id_type_salle=%s;
    '''
    mycursor.execute(sql, (id,))
    type_salle = mycursor.fetchone()

    return render_template('type_salle/edit_type_salle.html', type_salle=type_salle)

@app.route('/type-salle/edit', methods=['POST'])
def valid_edit_type_salle():
    print('''modification du participant''')
    mycursor = get_db().cursor()
    id = request.form.get('id')

    # Récupération de toutes les valeurs entrées dans le EDIT
    nom_type_salle = request.form.get('nom_type_salle')
    type_cours = request.form.get('type_cours')

    options = (nom_type_salle, type_cours, id)
    sql = '''
    UPDATE type_salle
    SET nom_type_salle = %s, type_cours = %s
    WHERE id_type_salle=%s;
    '''
    mycursor.execute(sql, options)
    get_db().commit()

    return redirect('/type-salle/show')

@app.route('/type-salle/delete')
def delete_type_salle():
    print('''suppression d'une salle de cours''')
    id = request.args.get('id', 0)
    mycursor = get_db().cursor()

    sql = '''
    SELECT COUNT(id_salle) as nbSalle
    FROM salle_cours
    WHERE type_salle_id = %s;
    '''
    mycursor.execute(sql, (id,))
    nbSalle = mycursor.fetchone()['nbSalle']

    if nbSalle > 0: # Vérifie si le nombre de salle associée au type est plus grand que 0
        sql = '''
        SELECT *
        FROM salle_cours
        WHERE type_salle_id = %s;
        '''
        mycursor.execute(sql, (id,))
        liste_salles = mycursor.fetchall()
        return render_template('type_salle/delete_type_salle.html',
                               liste_salles=liste_salles, nbSalle=nbSalle)

    else:
        sql = ''' DELETE FROM type_salle WHERE id_type_salle = %s '''
        mycursor.execute(sql, (id,))
        get_db().commit()
        return redirect('/type-salle/show')

@app.route('/type-salle/delete-salle')
def delete_more_type_salle():
    print('''suppression de clées étrangères''')
    mycursor = get_db().cursor()
    id_salle = request.args.get('id_salle', 0)
    id_type = request.args.get('id_type', 0)

    sql = ''' DELETE FROM salle_cours WHERE id_salle = %s; '''
    mycursor.execute(sql, (id_salle,))
    get_db().commit()

    return redirect('/type-salle/delete?id=' + id_type) # Utilise la seconde clé pour rafraichir la page

if __name__ == '__main__': # Permet de lancer l'application à travers l'instance de app que si celle-ci existe ('if' est nécessaire)
    app.run()
