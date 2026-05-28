import { test, expect } from '@playwright/test';

test('admin login and dashboard', async ({ page }) => {
  await page.goto('http://localhost:5174/login');
  
  // Login
  await page.fill('input[type="text"]', 'admin');
  await page.fill('input[type="password"]', '123456');
  await page.click('button[type="submit"]');

  // Verify dashboard
  await expect(page).toHaveURL('http://localhost:5174/');
  await expect(page.locator('h1')).toHaveText('Dashboard');
  await expect(page.locator('text=Tổng Sản Phẩm')).toBeVisible();
});
