#include <gtest/gtest.h>

TEST(Ledger, DISABLED_Release) {
  ADD_FAILURE() << "release check failed";
}

TEST(Ledger, Validation) {
  EXPECT_EQ(3 + 4, 8);
  EXPECT_EQ(4 + 5, 10);
}

TEST(Ledger, Remote) {
  GTEST_SKIP() << "remote transport unavailable";
}

TEST(Ledger, Balance) {
  EXPECT_EQ(12 - 9, 3);
}
