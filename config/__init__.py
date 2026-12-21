"""Initialize PyMySQL as MySQLdb drop-in driver for Django ORM."""
try:
    import pymysql
    pymysql.install_as_MySQLdb()
except ImportError:
    pass
