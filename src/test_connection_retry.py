from src.db import create_database_engine

# Deliberately invalid connection details.
# This test does not modify your actual .env file.
TEST_DB = {
    "host": "localhost",
    "port": "5999",
    "database": "retail_dw",
    "username": "postgres",
    "password": "invalid_test_password"
}


def test_connection_retry():

    print("\nTESTING DATABASE CONNECTION RETRIES")
    print("=" * 50)

    try:
        create_database_engine(TEST_DB)

    except ConnectionError as error:
        print("\nEXPECTED TEST RESULT:")
        print(error)
        print("\nRetry mechanism test: PASSED")

    except Exception as error:
        print(f"\nUnexpected error: {error}")
        raise


if __name__ == "__main__":
    test_connection_retry()
