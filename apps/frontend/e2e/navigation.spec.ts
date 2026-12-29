import { expect, test } from '@playwright/test';

test('loads a lazy route and navigates between learning pages', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto('/');

  await expect(page.getByRole('heading', { name: /Selamat datang di NEXUS/i })).toBeVisible();
  await page.getByRole('link', { name: 'Learning Paths' }).first().click();
  await expect(page.getByRole('heading', { name: 'Learning Paths' })).toBeVisible();
});

test('mobile navigation traps focus and closes with Escape', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/');

  const trigger = page.getByRole('button', { name: 'Buka navigasi' });
  await trigger.click();
  const dialog = page.getByRole('dialog', { name: 'Menu navigasi' });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByRole('link', { name: /NEXUS NetEng & Cyber Lab/i })).toBeFocused();

  await page.keyboard.press('Shift+Tab');
  await expect(dialog.getByRole('link', { name: /Backup & Settings/i })).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(dialog.getByRole('link', { name: /NEXUS NetEng & Cyber Lab/i })).toBeFocused();

  await page.keyboard.press('Escape');
  await expect(dialog).toBeHidden();
  await expect(trigger).toBeFocused();
});
