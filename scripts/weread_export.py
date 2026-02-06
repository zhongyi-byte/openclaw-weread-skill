#!/usr/bin/env python3
"""
微信读书笔记导出工具
自动导出标注、想法、书评
"""

import requests
import json
import os
import sys
import argparse
from datetime import datetime, timedelta
from pathlib import Path

class WeReadExporter:
    """微信读书导出器"""
    
    def __init__(self, config_path=None):
        self.config = self._load_config(config_path)
        self.vid = self.config.get('vid')
        self.skey = self.config.get('skey')
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json',
        })
        
        if not self.vid or not self.skey:
            raise ValueError("Missing vid or skey in config")
    
    def _load_config(self, config_path):
        """加载配置"""
        if not config_path:
            config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'weread.json')
        
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        
        # 默认配置
        return {
            'output_format': 'markdown',
            'output_dir': '/root/workspace/weread-notes',
            'sync_to_obsidian': False,
            'export_highlights': True,
            'export_thoughts': True,
            'export_reviews': True
        }
    
    def _api_request(self, url, params=None):
        """发送 API 请求"""
        cookies = {
            'wr_vid': self.vid,
            'wr_skey': self.skey
        }
        
        try:
            response = self.session.get(url, cookies=cookies, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"❌ API 请求失败: {e}")
            return None
    
    def get_bookshelf(self):
        """获取书架列表"""
        url = 'https://weread.qq.com/web/book/bookShelf'
        data = self._api_request(url)
        
        if data and 'books' in data:
            return data['books']
        return []
    
    def get_book_info(self, book_id):
        """获取书籍信息"""
        url = f'https://weread.qq.com/web/book/info?bookId={book_id}'
        return self._api_request(url)
    
    def get_highlights(self, book_id):
        """获取书籍标注"""
        url = f'https://weread.qq.com/web/book/bookmarklist?bookId={book_id}'
        data = self._api_request(url)
        
        if data and 'updated' in data:
            return data['updated']
        return []
    
    def get_reviews(self, book_id):
        """获取书评"""
        url = f'https://weread.qq.com/web/book/reviewlist?bookId={book_id}&listType=11'
        data = self._api_request(url)
        
        if data and 'reviews' in data:
            return data['reviews']
        return []
    
    def export_book(self, book, format='markdown'):
        """导出单本书籍"""
        book_id = book.get('bookId')
        title = book.get('title', 'Unknown')
        author = book.get('author', 'Unknown')
        
        print(f"📖 正在导出: 《{title}》")
        
        # 获取数据
        highlights = self.get_highlights(book_id) if self.config.get('export_highlights') else []
        reviews = self.get_reviews(book_id) if self.config.get('export_reviews') else []
        
        if format == 'markdown':
            return self._export_markdown(book, highlights, reviews)
        elif format == 'json':
            return self._export_json(book, highlights, reviews)
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def _export_markdown(self, book, highlights, reviews):
        """导出为 Markdown"""
        title = book.get('title', 'Unknown')
        author = book.get('author', 'Unknown')
        cover = book.get('cover', '')
        
        md_content = f"""# 《{title}》

**作者**: {author}  
**导出时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}

---

"""
        
        # 添加标注
        if highlights:
            md_content += "## 💡 标注\n\n"
            for h in highlights:
                chapter = h.get('chapterTitle', '未知章节')
                content = h.get('markText', '')
                thought = h.get('thought', '')
                
                md_content += f"### {chapter}\n\n"
                md_content += f"> {content}\n\n"
                
                if thought:
                    md_content += f"💭 **想法**: {thought}\n\n"
                
                md_content += "---\n\n"
        
        # 添加书评
        if reviews:
            md_content += "## 📝 书评\n\n"
            for r in reviews:
                content = r.get('content', '')
                md_content += f"{content}\n\n"
                md_content += "---\n\n"
        
        # 添加统计
        md_content += f"""## 📊 统计

- 总标注: {len(highlights)} 条
- 书评: {len(reviews)} 条
- 书籍 ID: {book.get('bookId')}
"""
        
        return md_content
    
    def _export_json(self, book, highlights, reviews):
        """导出为 JSON"""
        data = {
            'book_id': book.get('bookId'),
            'title': book.get('title'),
            'author': book.get('author'),
            'cover': book.get('cover'),
            'export_time': datetime.now().isoformat(),
            'highlights': highlights,
            'reviews': reviews,
            'stats': {
                'highlights_count': len(highlights),
                'reviews_count': len(reviews)
            }
        }
        return json.dumps(data, ensure_ascii=False, indent=2)
    
    def export_all(self, format=None, output_dir=None, since_days=None):
        """导出所有书籍"""
        format = format or self.config.get('output_format', 'markdown')
        output_dir = output_dir or self.config.get('output_dir', '/root/workspace/weread-notes')
        
        # 创建输出目录
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        # 获取书架
        books = self.get_bookshelf()
        if not books:
            print("❌ 没有找到书籍，请检查 Cookie 是否有效")
            return []
        
        print(f"📚 找到 {len(books)} 本书籍")
        
        exported = []
        failed = []
        
        for book in books:
            try:
                # 检查时间过滤
                if since_days:
                    # 这里简化处理，实际应该检查最后阅读时间
                    pass
                
                content = self.export_book(book, format)
                
                # 保存文件
                title = book.get('title', 'Unknown').replace('/', '-')
                filename = f"{title}.{format}"
                filepath = os.path.join(output_dir, filename)
                
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(content)
                
                exported.append({
                    'title': book.get('title'),
                    'filepath': filepath,
                    'format': format
                })
                
                print(f"  ✅ 已保存: {filename}")
                
            except Exception as e:
                print(f"  ❌ 导出失败 《{book.get('title')}》: {e}")
                failed.append(book.get('title'))
        
        print(f"\n📊 导出完成: {len(exported)} 本成功, {len(failed)} 本失败")
        
        # 同步到 Obsidian
        if self.config.get('sync_to_obsidian'):
            self._sync_to_obsidian(exported)
        
        return exported
    
    def _sync_to_obsidian(self, exported_files):
        """同步到 Obsidian"""
        obsidian_dir = self.config.get('obsidian_dir')
        if not obsidian_dir:
            return
        
        Path(obsidian_dir).mkdir(parents=True, exist_ok=True)
        
        print(f"\n🔄 同步到 Obsidian...")
        for item in exported_files:
            src = item['filepath']
            dst = os.path.join(obsidian_dir, os.path.basename(src))
            
            try:
                import shutil
                shutil.copy2(src, dst)
                print(f"  ✅ 已同步: {os.path.basename(src)}")
            except Exception as e:
                print(f"  ❌ 同步失败: {e}")
    
    def get_stats(self):
        """获取阅读统计"""
        books = self.get_bookshelf()
        
        total_books = len(books)
        finished_books = sum(1 for b in books if b.get('finishReading'))
        reading_books = sum(1 for b in books if b.get('reading'))
        
        # 计算总阅读时长（如果有数据）
        total_read_time = sum(b.get('totalReadTime', 0) for b in books)
        
        stats = {
            'total_books': total_books,
            'finished': finished_books,
            'reading': reading_books,
            'total_read_time_minutes': total_read_time,
            'export_time': datetime.now().isoformat()
        }
        
        return stats

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='微信读书笔记导出工具')
    parser.add_argument('--config', '-c', help='配置文件路径')
    parser.add_argument('--all', action='store_true', help='导出所有书籍')
    parser.add_argument('--this-week', action='store_true', help='导出本周新增的笔记')
    parser.add_argument('--book', '-b', help='导出特定书籍')
    parser.add_argument('--format', '-f', default='markdown', choices=['markdown', 'json'], help='输出格式')
    parser.add_argument('--output', '-o', help='输出目录')
    parser.add_argument('--stats', action='store_true', help='显示阅读统计')
    parser.add_argument('--sync', action='store_true', help='同步到 Obsidian')
    
    args = parser.parse_args()
    
    try:
        exporter = WeReadExporter(args.config)
        
        if args.stats:
            stats = exporter.get_stats()
            print("📊 阅读统计")
            print(f"  总书籍: {stats['total_books']}")
            print(f"  已读完: {stats['finished']}")
            print(f"  阅读中: {stats['reading']}")
            print(f"  总阅读时长: {stats['total_read_time_minutes']} 分钟")
        
        elif args.all:
            exporter.export_all(format=args.format, output_dir=args.output)
        
        elif args.this_week:
            exporter.export_all(format=args.format, output_dir=args.output, since_days=7)
        
        elif args.book:
            # 导出特定书籍
            books = exporter.get_bookshelf()
            target = None
            for b in books:
                if args.book in b.get('title', ''):
                    target = b
                    break
            
            if target:
                content = exporter.export_book(target, args.format)
                output_dir = args.output or exporter.config.get('output_dir')
                Path(output_dir).mkdir(parents=True, exist_ok=True)
                
                filename = f"{target['title'].replace('/', '-')}.{args.format}"
                filepath = os.path.join(output_dir, filename)
                
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(content)
                
                print(f"✅ 已导出: {filepath}")
            else:
                print(f"❌ 未找到书籍: {args.book}")
        
        else:
            parser.print_help()
    
    except Exception as e:
        print(f"❌ 错误: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
