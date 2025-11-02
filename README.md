# A Coruña (Galicia, Spain) city buses in real time

[Live demo](https://brauliomendez.com/busescoruna/)

![Live demo screenshot](busescoruna.png)

## How to use
```
cd backend
pip install -r requirements.txt
pip install uvicorn
cd app
uvicorn main:app
```

Other terminal
```
cd frontend
python -m http.server 80
```

---

`routes.json` and `stops.csv` files in `backend/app` can be generated with `main.py` (commented code) but that data shouldn't change frequently.