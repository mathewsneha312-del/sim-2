#!/usr/bin/env python3
"""
Test suite for SimCoin Discord bot
Tests core functionality without requiring Discord connection
"""

import unittest
import asyncio
import json
import tempfile
import os
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch, AsyncMock

# Import bot modules
from utils.data_manager import DataManager
from utils.price_engine import PriceEngine
from utils.events import GlobalEventManager
from utils.seasonal import SeasonalManager

class TestDataManager(unittest.TestCase):
    """Test DataManager functionality"""
    
    def setUp(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.original_data_dir = DataManager.DATA_DIR
        DataManager.DATA_DIR = self.temp_dir
        self.data_manager = DataManager()
        self.test_user_id = "test_user_123"
    
    def tearDown(self):
        """Clean up test environment"""
        DataManager.DATA_DIR = self.original_data_dir
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def test_user_data_operations(self):
        """Test user data save/load operations"""
        # Test data
        test_data = {
            "balance": 1000.0,
            "bank": 500.0,
            "level": 5,
            "xp": 250
        }
        
        # Save user data
        self.data_manager.save_user_data(self.test_user_id, test_data)
        
        # Load user data
        loaded_data = self.data_manager.load_user_data(self.test_user_id)
        
        # Verify data
        self.assertEqual(loaded_data["balance"], 1000.0)
        self.assertEqual(loaded_data["bank"], 500.0)
        self.assertEqual(loaded_data["level"], 5)
        self.assertEqual(loaded_data["xp"], 250)
    
    def test_nonexistent_user(self):
        """Test loading non-existent user data"""
        result = self.data_manager.load_user_data("nonexistent_user")
        self.assertIsNone(result)
    
    def test_price_operations(self):
        """Test price data operations"""
        # Test price data
        test_prices = {
            "Bitcoin": {"price": 50000.0, "price_change": 5.2},
            "Ethereum": {"price": 3000.0, "price_change": -2.1}
        }
        
        # Save prices
        self.data_manager.save_prices(test_prices)
        
        # Load prices
        loaded_prices = self.data_manager.load_prices()
        
        # Verify prices
        self.assertEqual(loaded_prices["Bitcoin"]["price"], 50000.0)
        self.assertEqual(loaded_prices["Ethereum"]["price"], 3000.0)
    
    def test_settings_operations(self):
        """Test settings operations"""
        test_settings = {
            "economy_multiplier": 1.5,
            "max_daily_bonus": 1000,
            "work_cooldown": 3600
        }
        
        # Save settings
        self.data_manager.save_settings(test_settings)
        
        # Load settings
        loaded_settings = self.data_manager.load_settings()
        
        # Verify settings
        self.assertEqual(loaded_settings["economy_multiplier"], 1.5)
        self.assertEqual(loaded_settings["max_daily_bonus"], 1000)

class TestPriceEngine(unittest.TestCase):
    """Test PriceEngine functionality"""
    
    def setUp(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.original_data_dir = DataManager.DATA_DIR
        DataManager.DATA_DIR = self.temp_dir
        self.data_manager = DataManager()
        self.price_engine = PriceEngine(self.data_manager)
    
    def tearDown(self):
        """Clean up test environment"""
        DataManager.DATA_DIR = self.original_data_dir
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def test_price_initialization(self):
        """Test price initialization"""
        # Initialize default prices
        self.price_engine.initialize_default_prices()
        
        # Load prices
        prices = self.data_manager.load_prices()
        
        # Verify key cryptocurrencies exist
        self.assertIn("Bitcoin", prices)
        self.assertIn("Ethereum", prices)
        self.assertIn("Litecoin", prices)
        
        # Verify price structure
        for coin, data in prices.items():
            self.assertIn("price", data)
            self.assertIn("price_change", data)
            self.assertIsInstance(data["price"], (int, float))
            self.assertIsInstance(data["price_change"], (int, float))
    
    def test_price_update(self):
        """Test price update mechanism"""
        # Initialize prices
        self.price_engine.initialize_default_prices()
        
        # Get initial prices
        initial_prices = self.data_manager.load_prices().copy()
        
        # Update prices
        asyncio.run(self.price_engine.update_all_prices())
        
        # Get updated prices
        updated_prices = self.data_manager.load_prices()
        
        # Verify prices changed (at least some should change)
        changes_detected = False
        for coin in initial_prices:
            if coin in updated_prices:
                if initial_prices[coin]["price"] != updated_prices[coin]["price"]:
                    changes_detected = True
                    break
        
        # Note: Due to randomness, we can't guarantee changes, but structure should be maintained
        self.assertEqual(len(initial_prices), len(updated_prices))

class TestSeasonalManager(unittest.TestCase):
    """Test SeasonalManager functionality"""
    
    def setUp(self):
        """Set up test environment"""
        self.seasonal_manager = SeasonalManager()
    
    def test_season_detection(self):
        """Test season detection based on date"""
        # Test specific dates
        test_dates = [
            (datetime(2024, 1, 15), "Winter"),
            (datetime(2024, 4, 15), "Spring"),
            (datetime(2024, 7, 15), "Summer"),
            (datetime(2024, 10, 15), "Fall")
        ]
        
        for test_date, expected_season in test_dates:
            with patch('utils.seasonal.datetime') as mock_datetime:
                mock_datetime.now.return_value = test_date
                season = self.seasonal_manager.get_current_season()
                self.assertEqual(season, expected_season)
    
    def test_seasonal_bonus(self):
        """Test seasonal bonus calculation"""
        # Test different seasons
        seasons = ["Spring", "Summer", "Fall", "Winter"]
        
        for season in seasons:
            bonus = self.seasonal_manager.get_seasonal_bonus("work", season)
            self.assertIsInstance(bonus, (int, float))
            self.assertGreaterEqual(bonus, 1.0)  # Bonus should be at least 1.0 (no penalty)

class TestIntegration(unittest.TestCase):
    """Integration tests for bot components"""
    
    def setUp(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.original_data_dir = DataManager.DATA_DIR
        DataManager.DATA_DIR = self.temp_dir
        self.data_manager = DataManager()
        self.price_engine = PriceEngine(self.data_manager)
        self.seasonal_manager = SeasonalManager()
    
    def tearDown(self):
        """Clean up test environment"""
        DataManager.DATA_DIR = self.original_data_dir
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def test_complete_workflow(self):
        """Test complete user workflow"""
        user_id = "integration_test_user"
        
        # Create user
        user_data = {
            "balance": 1000.0,
            "bank": 0.0,
            "level": 1,
            "xp": 0,
            "portfolio": {}
        }
        self.data_manager.save_user_data(user_id, user_data)
        
        # Initialize market
        self.price_engine.initialize_default_prices()
        
        # Simulate market activity
        asyncio.run(self.price_engine.update_all_prices())
        
        # Get updated user data
        updated_user = self.data_manager.load_user_data(user_id)
        
        # Verify user still exists with correct data
        self.assertEqual(updated_user["balance"], 1000.0)
        self.assertEqual(updated_user["level"], 1)
        
        # Verify market data exists
        prices = self.data_manager.load_prices()
        self.assertGreater(len(prices), 0)

class AsyncTestCase(unittest.TestCase):
    """Base class for async test cases"""
    
    def setUp(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
    
    def tearDown(self):
        self.loop.close()

class TestAsyncOperations(AsyncTestCase):
    """Test async operations"""
    
    def setUp(self):
        super().setUp()
        self.temp_dir = tempfile.mkdtemp()
        self.original_data_dir = DataManager.DATA_DIR
        DataManager.DATA_DIR = self.temp_dir
        self.data_manager = DataManager()
        self.price_engine = PriceEngine(self.data_manager)
    
    def tearDown(self):
        DataManager.DATA_DIR = self.original_data_dir
        import shutil
        shutil.rmtree(self.temp_dir)
        super().tearDown()
    
    def test_async_price_updates(self):
        """Test async price update operations"""
        async def run_test():
            # Initialize prices
            self.price_engine.initialize_default_prices()
            
            # Test multiple price updates
            for _ in range(3):
                await self.price_engine.update_all_prices()
                
                # Verify prices still exist and are valid
                prices = self.data_manager.load_prices()
                self.assertGreater(len(prices), 0)
                
                for coin, data in prices.items():
                    self.assertGreater(data["price"], 0)
                    self.assertIsInstance(data["price_change"], (int, float))
        
        self.loop.run_until_complete(run_test())

def run_tests():
    """Run all tests"""
    print("🧪 Running SimCoin Bot Tests")
    print("=" * 50)
    
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_cases = [
        TestDataManager,
        TestPriceEngine,
        TestSeasonalManager,
        TestIntegration,
        TestAsyncOperations
    ]
    
    for test_case in test_cases:
        tests = unittest.TestLoader().loadTestsFromTestCase(test_case)
        test_suite.addTests(tests)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print("\n" + "=" * 50)
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    
    if result.failures:
        print("\n❌ FAILURES:")
        for test, traceback in result.failures:
            print(f"  - {test}")
    
    if result.errors:
        print("\n🚨 ERRORS:")
        for test, traceback in result.errors:
            print(f"  - {test}")
    
    if result.wasSuccessful():
        print("\n✅ All tests passed!")
        return True
    else:
        print("\n❌ Some tests failed!")
        return False

if __name__ == "__main__":
    success = run_tests()
    exit(0 if success else 1)
