const INTERACTIVE_ELEMENT_SELECTOR = [
  'button',
  'a',
  'input',
  'textarea',
  'select',
  'label',
  '[role="button"]',
  '[role="link"]',
  '[contenteditable="true"]',
  '.el-button',
  '.el-link',
  '.el-input',
  '.el-textarea',
  '.el-select',
  '.el-switch',
  '.el-checkbox',
  '.el-radio',
  '.el-pagination',
  '.el-dropdown',
  '.el-upload',
  '.el-dialog',
  '.el-drawer',
  '.el-message-box',
  '.el-tabs__item',
  '.el-segmented__item',
].join(', ')

export const isInteractiveTarget = (target: EventTarget | null): boolean => {
  if (!(target instanceof Element)) {
    return false
  }
  return Boolean(target.closest(INTERACTIVE_ELEMENT_SELECTOR))
}

export const shouldIgnoreContainerClick = (event?: Event | null): boolean =>
  isInteractiveTarget(event?.target ?? null)
