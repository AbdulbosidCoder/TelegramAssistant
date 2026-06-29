import sqlite3
from datetime import datetime
from typing import Optional


class Database:
    def __init__(self, path_to_db: str = "main.db"):
        self.path_to_db = path_to_db
        self._conn = sqlite3.connect(self.path_to_db)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")

    # ------------------------------------------------------------------ #
    #  Core executor                                                        #
    # ------------------------------------------------------------------ #

    def execute(
        self,
        sql: str,
        parameters: tuple = None,
        fetchone: bool = False,
        fetchall: bool = False,
        commit: bool = False,
    ) -> Optional[any]:
        if parameters is None:
            parameters = ()
        cursor = self._conn.cursor()
        cursor.execute(sql, parameters)
        if commit:
            self._conn.commit()
        if fetchone:
            return cursor.fetchone()
        if fetchall:
            return cursor.fetchall()
        return None

    @staticmethod
    def format_args(sql: str, parameters: dict):
        sql += " AND ".join(f"{col}=?" for col in parameters)
        return sql, tuple(parameters.values())

    def close(self):
        self._conn.close()

    # ------------------------------------------------------------------ #
    #  DDL                                                                  #
    # ------------------------------------------------------------------ #

    def create_tables(self):
        self._conn.executescript(
            """
            PRAGMA foreign_keys = ON;

            CREATE TABLE IF NOT EXISTS Employer (
                Id          INTEGER PRIMARY KEY AUTOINCREMENT,
                EmpId       TEXT    NOT NULL UNIQUE,
                Name        TEXT    NOT NULL,
                PhoneNumber TEXT    NOT NULL UNIQUE,
                created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
                last_online TEXT
            );

            CREATE TABLE IF NOT EXISTS Customer (
                Id             INTEGER PRIMARY KEY AUTOINCREMENT,
                EmpId          TEXT    NOT NULL REFERENCES Employer(EmpId),
                Created_at     TEXT    NOT NULL DEFAULT (datetime('now')),
                Name           TEXT    NOT NULL,
                CompanyName    TEXT    NOT NULL,
                INN            TEXT,
                StartDate      TEXT,
                EndDate        TEXT,
                ContractNumber TEXT
            );
            """
        )
        print("Tables created (or already exist).")

    # ================================================================== #
    #  Employer CRUD                                                        #
    # ================================================================== #

    # ── helper ─────────────────────────────────────────────────────────

    @staticmethod
    def _generate_emp_id(name: str) -> str:
        """'Nodera Buriyeva' → 'NB'"""
        return "".join(word[0].upper() for word in name.split() if word)

    # ── Create ─────────────────────────────────────────────────────────

    def add_employer(
        self,
        name: str,
        phone_number: str,
        emp_id: Optional[str] = None,
    ) -> Optional[sqlite3.Row]:
        """
        Insert a new Employer.
        emp_id is auto-generated from name initials if not supplied.
        """
        if emp_id is None:
            emp_id = self._generate_emp_id(name)
        created_at = datetime.now().isoformat(timespec="seconds")
        self.execute(
            "INSERT INTO Employer (EmpId, Name, PhoneNumber, created_at) VALUES (?, ?, ?, ?)",
            (emp_id, name, phone_number, created_at),
            commit=True,
        )
        return self.get_employer_by_emp_id(emp_id)

    # ── Read ───────────────────────────────────────────────────────────

    def get_employer_by_id(self, employer_id: int) -> Optional[sqlite3.Row]:
        return self.execute(
            "SELECT * FROM Employer WHERE Id=?", (employer_id,), fetchone=True
        )

    def get_employer_by_emp_id(self, emp_id: str) -> Optional[sqlite3.Row]:
        return self.execute(
            "SELECT * FROM Employer WHERE EmpId=?", (emp_id,), fetchone=True
        )

    def get_employer_by_phone(self, phone_number: str) -> Optional[sqlite3.Row]:
        return self.execute(
            "SELECT * FROM Employer WHERE PhoneNumber=?", (phone_number,), fetchone=True
        )

    def get_all_employers(self) -> list:
        return self.execute("SELECT * FROM Employer", fetchall=True) or []

    # ── Update ─────────────────────────────────────────────────────────

    def update_employer(self, emp_id: str, **kwargs) -> Optional[sqlite3.Row]:
        """
        Partial update by EmpId.
        Allowed kwargs: name, phone_number, last_online.
        Example: db.update_employer('NB', phone_number='+998990001122')
        """
        column_map = {
            "name": "Name",
            "phone_number": "PhoneNumber",
            "last_online": "last_online",
        }
        updates = {column_map[k]: v for k, v in kwargs.items() if k in column_map}
        if not updates:
            raise ValueError(f"No valid fields provided. Allowed: {list(column_map)}")
        set_clause = ", ".join(f"{col}=?" for col in updates)
        self.execute(
            f"UPDATE Employer SET {set_clause} WHERE EmpId=?",
            (*updates.values(), emp_id),
            commit=True,
        )
        return self.get_employer_by_emp_id(emp_id)

    def update_last_online(self, emp_id: str) -> None:
        """Stamp last_online to now for the given EmpId."""
        self.execute(
            "UPDATE Employer SET last_online=? WHERE EmpId=?",
            (datetime.now().isoformat(timespec="seconds"), emp_id),
            commit=True,
        )

    # ── Delete ─────────────────────────────────────────────────────────

    def delete_employer(self, emp_id: str) -> bool:
        """Returns True if a row was found and deleted."""
        if not self.get_employer_by_emp_id(emp_id):
            return False
        self.execute("DELETE FROM Employer WHERE EmpId=?", (emp_id,), commit=True)
        return True

    # ================================================================== #
    #  Customer CRUD                                                        #
    # ================================================================== #

    # ── Create ─────────────────────────────────────────────────────────

    def add_customer(
        self,
        emp_id: str,
        name: str,
        company_name: str,
        contract_number: str,
        start_date: Optional[str] = None,
        inn: Optional[str] = None,
    ) -> Optional[sqlite3.Row]:
        """
        Insert a new Customer.
        end_date is left empty — the Emp fills it later via set_end_date().
        """
        created_at = datetime.now().isoformat(timespec="seconds")
        self.execute(
            """
            INSERT INTO Customer
                (EmpId, Created_at, Name, CompanyName, INN, StartDate, ContractNumber)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (emp_id, created_at, name, company_name, inn, start_date, contract_number),
            commit=True,
        )
        return self.execute(
            "SELECT * FROM Customer WHERE EmpId=? AND ContractNumber=?",
            (emp_id, contract_number),
            fetchone=True,
        )

    # ── Read ───────────────────────────────────────────────────────────

    def get_customer_by_id(self, customer_id: int) -> Optional[sqlite3.Row]:
        return self.execute(
            "SELECT * FROM Customer WHERE Id=?", (customer_id,), fetchone=True
        )

    def get_customers_by_emp(self, emp_id: str) -> list:
        return self.execute(
            "SELECT * FROM Customer WHERE EmpId=?", (emp_id,), fetchall=True
        ) or []

    def get_all_customers(self) -> list:
        return self.execute("SELECT * FROM Customer", fetchall=True) or []

    def get_customers_by_filter(self, **kwargs) -> list:
        """
        Dynamic filter. Allowed kwargs: emp_id, name, company_name, inn.
        Example: db.get_customers_by_filter(company_name='Acme LLC')
        """
        column_map = {
            "emp_id": "EmpId",
            "name": "Name",
            "company_name": "CompanyName",
            "inn": "INN",
        }
        conditions = {column_map[k]: v for k, v in kwargs.items() if k in column_map}
        if not conditions:
            return self.get_all_customers()
        sql, params = self.format_args("SELECT * FROM Customer WHERE ", conditions)
        return self.execute(sql, params, fetchall=True) or []

    # ── Update ─────────────────────────────────────────────────────────

    def update_customer(self, customer_id: int, **kwargs) -> Optional[sqlite3.Row]:
        """
        Partial update by Id.
        Allowed kwargs: name, company_name, inn, start_date, end_date, contract_number.
        """
        column_map = {
            "name": "Name",
            "company_name": "CompanyName",
            "inn": "INN",
            "start_date": "StartDate",
            "end_date": "EndDate",
            "contract_number": "ContractNumber",
        }
        updates = {column_map[k]: v for k, v in kwargs.items() if k in column_map}
        if not updates:
            raise ValueError(f"No valid fields provided. Allowed: {list(column_map)}")
        set_clause = ", ".join(f"{col}=?" for col in updates)
        self.execute(
            f"UPDATE Customer SET {set_clause} WHERE Id=?",
            (*updates.values(), customer_id),
            commit=True,
        )
        return self.get_customer_by_id(customer_id)

    def set_end_date(self, customer_id: int, end_date: str) -> Optional[sqlite3.Row]:
        """Convenience: Emp closes a contract by setting EndDate."""
        return self.update_customer(customer_id, end_date=end_date)

    # ── Delete ─────────────────────────────────────────────────────────

    def delete_customer(self, customer_id: int) -> bool:
        """Returns True if a row was found and deleted."""
        if not self.get_customer_by_id(customer_id):
            return False
        self.execute("DELETE FROM Customer WHERE Id=?", (customer_id,), commit=True)
        return True


    def get_user(self, user_id: int) -> Optional[sqlite3.Row]:
        """Fetch a user by their Telegram user ID."""
        return self.execute(
            "SELECT * FROM Users WHERE user_id=?", (user_id,), fetchone=True
        )