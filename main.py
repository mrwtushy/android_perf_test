#!/usr/bin/env python3
"""
Android APP 性能测试平台主入口

本模块提供命令行接口，用于启动性能测试流程。
"""

import argparse
import logging

from config.config_loader import ConfigLoader
from controller.test_controller import TestController
from core.logging import init_logging, LogLevel


def setup_logging(log_level: int = LogLevel.INFO) -> None:
    """
    配置日志系统

    Args:
        log_level: 日志级别
    """
    init_logging(log_dir="output/logs", level=log_level)
    logger = logging.getLogger("perf_test")
    logger.info("日志系统初始化完成")


def parse_args() -> argparse.Namespace:
    """
    解析命令行参数

    Returns:
        解析后的参数命名空间
    """
    parser = argparse.ArgumentParser(description="Android APP 性能测试平台")
    parser.add_argument(
        "-c", "--config",
        type=str,
        default="config/config.yaml",
        help="配置文件路径 (默认: config/config.yaml)"
    )
    parser.add_argument(
        "-p", "--package",
        type=str,
        help="被测应用包名 (覆盖配置文件)"
    )
    parser.add_argument(
        "-d", "--device",
        type=str,
        help="设备ID (覆盖配置文件)"
    )
    parser.add_argument(
        "-o", "--output",
        type=str,
        help="输出目录 (覆盖配置文件)"
    )
    return parser.parse_args()


def main() -> None:
    """
    主函数入口

    负责初始化配置、日志系统，并启动测试流程。
    """
    # 解析命令行参数
    args = parse_args()

    # 设置日志
    setup_logging()
    logger = logging.getLogger("perf_test")

    try:
        # 加载配置
        config_loader = ConfigLoader(args.config)
        config = config_loader.load()

        # 应用命令行参数覆盖
        if args.package:
            config["monkey"]["package"] = args.package
        if args.device:
            config["device"]["device_id"] = args.device
        if args.output:
            config["global"]["output_dir"] = args.output

        logger.info("性能测试平台启动")
        logger.info(f'被测应用: {config["monkey"]["package"]}')
        logger.info(f'输出目录: {config["global"]["output_dir"]}')

        # 创建测试控制器并执行测试
        controller = TestController(config)
        controller.start_test()

        logger.info("性能测试完成")

    except Exception as e:
        logger.error(f"测试执行失败: {str(e)}", exc_info=True)
        raise


if __name__ == "__main__":
    main()
