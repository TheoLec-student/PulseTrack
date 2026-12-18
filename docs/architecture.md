# src/
## config.py
contient toutes les routes pour stocké les fichiers.

# model/
## database.py
Contient la création de la base de données avec les tables users, sessions and hr_samples.
users : 
pseudo  #Minimum
age     #Minimum
#Supplémentaire
FCmax => permet d'avoir une meilleur précision 
Fcrepos => permet de calculer le training load avec la méthode banister
sv1
sv2 => permet de calculer le training load avec la mérthode lucia

sessions : 
users_id =>ratacher à l'urtilisateur
date => faire une tracabilité
source_file => tracabilité
duration_min 
trimp_edward => pas besoin de la recalculer à chaque fois
trimp_banister
trimp_lucia

hr_samples : 
session_id => rattacher à une session
time
heart_rate


## profile.py
Gere la création de profile et l'ajout de nouveau profil dans la base de données
Pour éviter des erreurs pas possible de mettre des accent ou des espaces dans le pseudo.

## __init__.py
permet de faire appelle à d'autre fonction.

## training_load.py
Calcul du training load méthodes edward
si pas de fcmax données calculer la fc max théorique avec la méthode tanaka proche du réel ;FCmax théorique (Tanaka) : 208 - 0,7 x âge.
Si la FC mesurée dépasse la FCmax de référence, c'est elle qui sert de FCmax pour la séance. et enregister pour les suivantes.


