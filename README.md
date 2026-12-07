# ICT2216 Secure Software Development (Team 12)
## Project Description
The team develops a web-based café application, catering for three distinct roles, namely the customers, staff members, and chefs. For customers, the platform will facilitate table reservations, food ordering via the application, and payment processing during the food ordering process. On the other hand, staff members will have access to the management portion of the system for managing customers’ table reservations, including editing and cancellation. Additionally, they will also have the ability to manage the café’s menu items, including adding new menu items and modifying or deleting existing ones. Last but not least, the chefs will be provided with an interface to view and manage food orders, allowing them to prepare food orders efficiently as soon as customers place them.

## Installation of dependencies
Open CMD by running as Administrator
Change directory to the project folder ....\SSD_Team12

Run the following command in order.
```
py -m venv .venv
```
```
.venv\Scripts\activate
```
```
python -m pip install -r webapp/requirements.txt
```

## Deployment of Web Application
Open CMD by running as Administrator.
Change directory to the project folder ....\SSD_Team12

Run the following command.
```
.venv\Scripts\activate
```
Build MySQL database using Docker compose
```
docker compose -f "docker-compose-dev.yml" up db --build
```
Build Django Web Application using Docker compose
```
docker compose -f "docker-compose-dev.yml" up web --build
```

Open http://127.0.0.1:8000 (local host) on the browser to access the application.
```
127.0.0.1:8000
```
