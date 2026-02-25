/**
 * MD文档生成器
 * 用于在修改代码时自动生成MD文档
 */

// MD文档模板
const MD_TEMPLATE = `# {{title}}

## 概述
{{description}}

## 修改详情
- **修改时间**: {{updateTime}}
- **修改文件**: {{fileName}}
- **修改行数**: {{lineCount}} 行

## 修改内容
\`\`\`{{language}}
{{code}}
\`\`\`

## 功能说明
{{functionality}}

## 使用示例
{{example}}

## 注意事项
{{notes}}

---
*本文档由系统自动生成于 {{generatedTime}}*
`;

interface ChangeInfo {
  fileName: string;
  filePath: string;
  lineCount: number;
  code: string;
  language: string;
  title?: string;
  description?: string;
  functionality?: string;
  example?: string;
  notes?: string;
}

/**
 * 生成MD文档内容
 * @param changeInfo 变更信息
 * @returns MD文档内容
 */
export function generateMarkdown(changeInfo: ChangeInfo): string {
  const {
    fileName,
    lineCount,
    code,
    language,
    title = `代码变更: ${fileName}`,
    description = `该文档描述了对 ${fileName} 文件的修改`,
    functionality = '此修改实现了特定功能或修复了某些问题',
    example = '请在此处添加使用示例',
    notes = '请注意代码的兼容性和性能影响'
  } = changeInfo;

  const now = new Date();
  const updateTime = now.toLocaleString('zh-CN');
  const generatedTime = now.toISOString();

  return MD_TEMPLATE
    .replace('{{title}}', title)
    .replace('{{description}}', description)
    .replace('{{updateTime}}', updateTime)
    .replace('{{fileName}}', fileName)
    .replace('{{lineCount}}', lineCount.toString())
    .replace('{{code}}', code)
    .replace('{{language}}', language)
    .replace('{{functionality}}', functionality)
    .replace('{{example}}', example)
    .replace('{{notes}}', notes)
    .replace('{{generatedTime}}', generatedTime);
}

/**
 * 保存MD文档到指定位置
 * @param content MD文档内容
 * @param fileName 文件名
 * @param outputPath 输出路径
 */
export async function saveMarkdown(content: string, fileName: string, outputPath: string = 'docs'): Promise<void> {
  try {
    // 在实际应用中，这里可能需要调用后端API来保存文件
    // 或者使用浏览器的文件下载功能
    console.log(`📝 生成MD文档: ${fileName}`);
    console.log(`📂 输出路径: ${outputPath}`);
    console.log(`📄 文档内容长度: ${content.length} 字符`);
    
    // 模拟保存过程
    await new Promise(resolve => setTimeout(resolve, 100));
    
    console.log(`✅ MD文档已生成: ${fileName}`);
  } catch (error) {
    console.error(`❌ 保存MD文档失败: ${error}`);
    throw error;
  }
}

/**
 * 监听代码变更并自动生成MD文档
 * @param callback 代码变更回调函数
 */
export function watchCodeChanges(callback: (changeInfo: ChangeInfo) => void): void {
  // 在实际应用中，这里可能需要集成到开发工具或IDE中
  // 或者通过文件系统监控来实现
  
  console.log('🔍 开始监听代码变更...');
  
  // 模拟代码变更监听
  const mockChanges: ChangeInfo[] = [
    {
      fileName: 'example.js',
      filePath: '/src/example.js',
      lineCount: 42,
      code: `function example() {
  console.log('This is an example function');
  return true;
}`,
      language: 'javascript',
      title: '示例函数修改',
      description: '该修改优化了示例函数的性能',
      functionality: '提高了函数执行效率',
      example: `const result = example();
console.log(result); // true`,
      notes: '注意函数返回值类型的兼容性'
    }
  ];
  
  // 模拟定期触发变更事件
  setInterval(() => {
    const randomChange = mockChanges[Math.floor(Math.random() * mockChanges.length)];
    callback(randomChange);
  }, 30000); // 每30秒触发一次
}

/**
 * 解析代码注释生成文档内容
 * @param code 代码内容
 * @returns 解析后的文档信息
 */
export function parseCodeComments(code: string): Partial<ChangeInfo> {
  const docInfo: Partial<ChangeInfo> = {};
  
  // 提取JSDoc风格的注释
  const jsDocRegex = /\/\*\*([\s\S]*?)\*\//g;
  const jsDocMatch = jsDocRegex.exec(code);
  
  if (jsDocMatch) {
    const comment = jsDocMatch[1];
    // 简单解析注释内容
    const titleMatch = /@title\s+(.*)/.exec(comment);
    const descMatch = /@description\s+(.*)/.exec(comment);
    const exampleMatch = /@example\s+([\s\S]*?)\s*(?:@[a-zA-Z]|$)/.exec(comment);
    const noteMatch = /@note\s+(.*)/.exec(comment);
    
    if (titleMatch) docInfo.title = titleMatch[1].trim();
    if (descMatch) docInfo.description = descMatch[1].trim();
    if (exampleMatch) docInfo.example = exampleMatch[1].trim();
    if (noteMatch) docInfo.notes = noteMatch[1].trim();
  }
  
  return docInfo;
}

export default {
  generateMarkdown,
  saveMarkdown,
  watchCodeChanges,
  parseCodeComments
};