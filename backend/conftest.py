import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

# Force demo/mock mode + isolated test database for all tests
os.environ["AI_PROVIDER"] = "mock"
os.environ["DATABASE_URL"] = "sqlite:///./test_samanta.db"
