import { Controller, Post, Body } from '@nestjs/common';
import { ComplianceService } from './compliance.service';
import { IsString, IsOptional, IsIn } from 'class-validator';

class ComplianceRequestDto {
  @IsString()
  request_text: string;

  @IsOptional()
  @IsIn(['HR', 'Finance', 'Operations'])
  department_override?: string;
}

class DetectRequestDto {
  @IsString()
  text: string;
}

@Controller('api')
export class ComplianceController {
  constructor(private readonly complianceService: ComplianceService) {}

  @Post('compliance')
  async processCompliance(@Body() body: ComplianceRequestDto) {
    return this.complianceService.processRequest(body.request_text, body.department_override || null);
  }

  @Post('router/detect')
  detectDepartment(@Body() body: DetectRequestDto) {
    return this.complianceService.detectRouterOnly(body.text);
  }
}
